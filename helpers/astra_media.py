"""Validate a single in-memory Strudel MediaRecorder clip before sharing it."""
from __future__ import annotations

import base64
import binascii
import io
import json
import math
import shutil
import subprocess
import threading
import wave
from dataclasses import dataclass

from .service import StudioError

MAX_BYTES = 4 * 1024 * 1024
MAX_DURATION_MS = 10_000
PROBES = threading.BoundedSemaphore(2)


@dataclass(frozen=True, repr=False)
class Clip:
    data: bytes
    audio: bool
    video: bool
    started_at_ms: int
    duration_ms: int
    frames: tuple[bytes, ...] = ()


def _metadata(media, payload_fields):
    fields = {'audio', 'video', 'started_at_ms', 'duration_ms'} | payload_fields
    if not isinstance(media, dict) or set(media) != fields:
        raise StudioError('Send one recorded Studio clip.')
    audio, video = media['audio'], media['video']
    if type(audio) is not bool or type(video) is not bool or not (audio or video):
        raise StudioError('Select music, video or both.')
    start, duration = media['started_at_ms'], media['duration_ms']
    if (type(start) is not int or not 0 < start <= 2**53 - 1
            or type(duration) is not int or not 0 < duration <= MAX_DURATION_MS):
        raise StudioError('Invalid recording time. Record at most 10 seconds.')
    return audio, video, start, duration


def _decode(text, limit):
    if not isinstance(text, str) or not text or len(text) > 4 * ((limit + 2) // 3):
        raise StudioError('Record a nonempty clip up to 4 MiB.')
    try:
        data = base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError):
        raise StudioError('Invalid clip encoding. Record again.') from None
    if not data or len(data) > limit:
        raise StudioError('Record a nonempty clip up to 4 MiB.')
    return data


def validate_codex(media) -> Clip:
    """The Codex proxy accepts inline sound and images, not Files uploads."""
    audio, video, start, duration = _metadata(media, {'pcm_base64', 'frames_base64'})
    frames = media['frames_base64']
    count = max(1, (duration + 250) // 500) if video else 0
    if not isinstance(frames, list) or len(frames) != count or (not audio and media['pcm_base64'] != ''):
        raise StudioError('The clip does not match its selected tracks. Record again.')
    # Fixed stereo signed 16-bit PCM at 48 kHz. Build the WAV ourselves so the
    # declared duration, channels and file contents cannot disagree.
    sound = b''
    if audio:
        pcm = _decode(media['pcm_base64'], MAX_DURATION_MS * 192)
        if len(pcm) % 4 or len(pcm) < 2400 or abs(len(pcm) / 192 - duration) > 500:
            raise StudioError('Invalid Studio soundtrack duration. Record again.')
        buf = io.BytesIO()
        with wave.open(buf, 'wb') as stream:
            stream.setparams((2, 2, 48000, 0, 'NONE', 'not compressed'))
            stream.writeframes(pcm)
        sound = buf.getvalue()
    remaining = MAX_BYTES - len(sound)
    pictures = []
    if frames:
        try:
            from PIL import Image
        except ImportError:
            raise StudioError('Agent Zero needs Pillow for Studio frames.') from None
    for frame in frames:
        data = _decode(frame, remaining)
        try:
            with Image.open(io.BytesIO(data), formats=['JPEG']) as image:
                if image.size != (768, 432) or image.mode != 'RGB':
                    raise ValueError
                clean = io.BytesIO()
                image.save(clean, 'JPEG', quality=90)
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
            raise StudioError('Invalid Studio frame. Record again.') from None
        remaining -= max(len(data), clean.tell())
        if remaining < 0:
            raise StudioError('Record a clip up to 4 MiB.')
        pictures.append(clean.getvalue())
    return Clip(sound, audio, video, start, duration, tuple(pictures))


def validate(media) -> Clip:
    audio, video, start, duration = _metadata(media, {'mime_type', 'data_base64'})
    if media['mime_type'] != ('video/mp4' if video else 'audio/webm'):
        raise StudioError('Use WebM audio or MP4 video with an optional soundtrack.')
    data = _decode(media['data_base64'], MAX_BYTES)
    if video:
        valid_header = data[4:8] == b'ftyp'
    else:
        valid_header = data.startswith(b'\x1aE\xdf\xa3') and b'webm' in data[:128]
    clip = Clip(data, audio, video, start, duration)
    if not valid_header or not _check_tracks(clip):
        raise StudioError('The clip does not match its tracks, format or duration. Record again.')
    return clip


def _check_tracks(clip):
    # Chromium WebM streams do not advertise a duration. Check actual packet times
    # for every track, including muted-video claims, with bounded demuxing via stdin.
    probe = shutil.which('ffprobe')
    if not probe:
        raise StudioError('Install FFmpeg (ffprobe) on the Agent Zero server to share clips.')
    if not PROBES.acquire(blocking=False):
        raise StudioError('Studio is checking other recordings. Try again shortly.')
    try:
        result = subprocess.run([
            probe, '-v', 'error', '-max_alloc', '16777216', '-protocol_whitelist', 'pipe',
            '-f', 'mov' if clip.video else 'matroska', '-read_intervals', '%+#2049',
            '-show_entries', 'stream=index,codec_name,codec_type,width,height,duration:'
                             'packet=stream_index,pts_time,duration_time',
            '-of', 'json', 'pipe:0',
        ], input=clip.data, capture_output=True, timeout=5, check=True)
        info = json.loads(result.stdout)
        streams, packets = info['streams'], info['packets']
        expected = {}
        if clip.video:
            expected['video'] = 'h264'
        if clip.audio:
            expected['audio'] = 'aac' if clip.video else 'opus'
        if (result.stderr or len(packets) > 2048 or len(streams) != len(expected)
                or {s['codec_type']: s['codec_name'] for s in streams} != expected):
            return False
        ends = {}
        for packet in packets:
            index = packet['stream_index']
            start, length = float(packet['pts_time']), float(packet['duration_time'])
            # Opus encoder pre-skip may produce a small negative first PTS.
            if not -0.1 <= start or not 0 < length or not math.isfinite(start + length):
                return False
            ends[index] = max(ends.get(index, 0), start + length)
        for stream in streams:
            if stream['codec_type'] == 'video' and not (
                    0 < stream['width'] <= 1920 and 0 < stream['height'] <= 1080):
                return False
            end = ends[stream['index']] * 1000
            # The recorder can start late or drop the last visualizer frame.
            if (not 0 < end <= MAX_DURATION_MS or abs(end - clip.duration_ms) > 1000
                    or float(stream.get('duration', 0)) * 1000 > MAX_DURATION_MS):
                return False
        return True
    except (OSError, subprocess.SubprocessError, KeyError, TypeError, ValueError):
        return False
    finally:
        PROBES.release()
