---
name: koala-sampler
description: "Exchange samples with Strudel and operate Koala Sampler on a connected desktop."
license: AGPL-3.0-or-later
tags: [koala, sampler, music, audio, desktop, strudel]
triggers: [Koala Sampler, send to Koala, import Koala sample, chop in Koala, Koala pads]
---
# Koala Sampler companion

Use Koala as an optional native companion to Strudel Studio. It is a separate installed application, not an embedded engine. Read [workflow.md](references/workflow.md) for sampling, sequencing, effects and export. The user chooses whether to work in Koala, Strudel, or both.

## Connect and inspect

Load `host-computer-use` and the backend skill advertised by `computer_use_remote` (for example `host-computer-use-macos`). Use the standard connected A0 CLI/Launcher host controls; the Agent Zero internal Linux Desktop is a different machine. Start with `list_windows`, inspect the actual Koala window, and prefer fresh, scoped native elements. A truncated window list is not evidence that Koala is closed. If needed, use the authorized native desktop UI to open the installed app and inspect again.

Do not grant host access, change exposed folders, install helper services, or replace a permission denial with shell automation. If the host is disconnected or denies control, report the precise requirement. Existing user-authorized host capabilities remain authoritative.

Observe the current song and selected pad before acting. Preserve existing music. Prefer an empty pad or a separately saved copy for new experiments; do not overwrite a pad, replace a song, clear a sequence or delete audio without the user's request. UI commands are attempts until a fresh screenshot or definitive app result confirms the effect.

Koala's custom-drawn pad interface may expose very few Accessibility nodes. After inspecting the current tree, use observed visual controls when named elements are absent; avoid repeatedly guessing app names or AX paths. Native file pickers can expose a different tree from the song window. If a keyboard shortcut reports success but the screenshot is unchanged, switch to the visible menu or file-picker controls instead of repeating it. Never hardcode a PID or coordinates from a previous session.

## Send from Strudel to Koala

1. `strudel_studio read` lists imported asset IDs/names. A synth pattern is code, not a sample: record the requested phrase first. After the take finishes, `keep_recording` with a valid sample `name` saves the latest WAV as an asset (up to 12 MB).
2. `strudel_studio koala_send` with `asset` (ID or name), optionally `piece`, transfers that asset through the existing authenticated Host Files provider. It returns a new `host_path`, relative path, byte count and SHA-256. It does not open Koala or load a pad.
3. Use native computer control to select a confirmed empty Koala pad, open Import Audio, and choose the returned file. On macOS, the File menu has **Import Audio File**, normally Cmd+J. Inspect the import preview and Load action; loading may target the selected pad. Verify the resulting waveform/pad label before claiming success.
4. Edit, trigger or sequence only as requested. Keep playback distinct from file transfer and waveform visibility; do not claim to have listened from a screenshot.

## Bring Koala audio back

Export the requested pad or sequence as WAV to an explicit location inside the connected host's exposed folder. Use a new filename. Choose RAW for unchanged sample audio or EDITED for pad edits baked in; sequences can export a mix, stems or buses where available. Then call `strudel_studio koala_import` with `path` relative to that host folder and a lowercase `name`. It reads at most 12 MB, validates audio bytes/hash, adds the sample to the active piece, and requests a browser refresh. Read `sounds` before using the returned name in code.

For an existing selected host audio file, the same import action works without exporting again. Do not scan unrelated folders. Large songs/stems need explicitly selected individual audio files within the studio's limits; a `.koala` project is not a WAV and must not be treated as one.

## Other Koala work

Use the native UI for trimming, envelopes, pitch, reverse, time stretching, chopping, resampling, pad routing, piano-roll notes, sequences, scenes and effects. Discover actual controls and enabled features from the app. Keyboard maps are customizable: verify defaults before musical input. Space toggles playback and must not be used as an unconditional Stop without inspecting current state. See the [official manual](https://manual.koalasampler.com/) and the bundled workflow reference.

Koala's MIDI/Link support does not make Strudel Studio's isolated iframe MIDI-capable. Do not promise synchronized transport, direct MIDI routing, automatic `.koala` generation, plugin hosting inside Strudel, or an undocumented Koala API. Native desktop control and audio-file exchange are the supported integration paths.
