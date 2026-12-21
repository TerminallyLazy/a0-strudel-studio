# Strudel Studio · Astra clips

Choose **Codex/ChatGPT Account** or **OpenAI** with `gpt-6.3-astra` in Responses mode. Share one short recording with one question. This is not a live stream. Studio does not need a camera, microphone, screen share or a key in the browser. A normal text question includes no media, even on Astra.

## Install, configure and use

1. Install **Strudel Studio v0.2.1 or later** in Agent Zero’s Plugin Hub on a v3 build with native Responses turns. Enable it for the chat/project, restart Agent Zero and reload Studio. Earlier v0.2.0 builds only support direct API clips.
2. Choose **one** connection for this chat:
   - **ChatGPT subscription:** In Agent Zero’s OAuth Connections, connect **Codex/ChatGPT Account** (`codex_oauth`). Select it for the main chat model, not just the utility model. Keep the built-in endpoint and Responses defaults. This path needs neither an OpenAI API key nor server FFmpeg. If the account cannot use Astra or a media type, Studio reports the error without switching to the paid API.
   - **OpenAI API:** Select `openai` and set `kwargs.a0_api_mode` to `responses`. Leave `api_base` blank or use `https://api.openai.com/v1`. Configure the API key in Agent Zero’s provider settings. Install FFmpeg’s `ffprobe` on the Agent Zero server’s PATH, including inside the container if applicable. This is separate from ChatGPT subscription usage.
3. Set the active chat model to `gpt-6.3-astra`. Never paste credentials into Studio. Switching providers discards a preview; record again for the new destination.
4. Enable audio, play the piece and open the **Agent Zero** pane. In **Astra clip**, choose **Music** for audio only, **Music + video** for video with synchronized Studio audio, or **Video only** for silent video. Both video modes show **visible editor lines and the live visualizer**. Studio renders them directly, without capturing your screen, webcam, microphone or other tabs. Code, comments and URLs in the frame may be sensitive, including anything you scroll into view while recording.
5. Choose **Record 8 s** and review the local preview before sending. Discard private material or record again using **Music** to leave editor lines out of the clip. Type a question such as *“When does the bass first mask the kick, and what code edit would you try?”* Wait for the current chat and queue to finish. Only **Send clip** shares the recording with OpenAI.

Use a browser with MediaRecorder and WebM/Opus for music, H.264 MP4 for the editor and visualizer and AAC for its optional soundtrack; browser/OS codec support varies. Chrome 159 was exercised with synthetic Studio music. If a mode is unavailable, use a supported browser or ordinary text chat. The capture target is 8 seconds to stay under Studio's 10-second server ceiling. The normal editor and text workflow do not require these codecs, OpenAI or FFmpeg.

## Evidence and scope

### Codex/ChatGPT Account

Studio uses Agent Zero’s authenticated loopback `/oauth/codex/v1/responses` route. The OAuth plugin handles sign-in, refresh, session metadata and the upstream stream. Studio does not read OAuth token files, use the direct API key, or call the Files API on this route. The [Codex input protocol](https://github.com/openai/codex/blob/main/codex-rs/protocol/src/models.rs) supports inline `input_audio` and `input_image`. A connected account does not guarantee model entitlement, available quota or support for every input type.

On **Send clip**, the browser decodes the same preview locally. It sends stereo PCM for music and samples **two still frames per second** for video. Agent Zero wraps the music as a WAV and sends it inline with timestamped JPEGs where selected. Combined mode uses the soundtrack from that recording; silent video has no sound. This is not a hosted MP4 read. Fast events between sampled frames may be missed. No clip is sent if preparation fails.

### Direct OpenAI API

See [Audio understanding](https://developers.openai.com/api/docs/guides/audio-understanding) and [Video understanding](https://developers.openai.com/api/docs/guides/tools-video-understanding) for the direct API contract. These examples do not establish ChatGPT plan availability.

- Audio understands music natively. The API accepts WAV (`audio/wav`), MP3 (`audio/mpeg`), M4A (`audio/mp4`), WebM (`audio/webm`), Ogg (`audio/ogg`) and raw mono 16-bit signed little-endian PCM (`audio/pcm`, 8–48 kHz, explicit format and rate). The API limits a recording to 20 minutes, 100 MiB uploaded or 50 MiB including the inline URL, and a request to 64 MiB decoded audio across all inputs, replay and tools. Studio sends **only WebM/Opus** as `{"type":"input_audio","audio_url":"data:audio/webm;base64,…"}`. No transcript or Files upload for audio-only clips.
- The documented hosted-video example uses MP4. No exhaustive hosted container list or specific hosted video size/duration cap is given there. Studio sends **only MP4** (silent or with its synchronized soundtrack) to `POST /v1/files` with `purpose=user_data`, then a user content part `{"type":"input_video_reference","execution":"server","file_id":"…"}` and the tool `{"type":"video_read","execution":"server"}`. The model chooses the segments to inspect. There is no invented inline `input_video`, second unsynchronized audio upload, or guarantee every frame or sound will be read. Hosted processing is not a local-only or zero-retention workflow. The original upload must be deleted or expire even where temporary copies are automatically removed. See [Files create](https://developers.openai.com/api/reference/resources/files/methods/create) and [delete](https://developers.openai.com/api/reference/resources/files/methods/delete).
- Client-executed video reads are **not** implemented: they require a separate metadata/read/replay loop (JPEG/PNG frames, WAV/M4A segments, 50 MiB per image or audio URL, <512 MiB aggregate inline URLs plus the decoded audio limit). A hosted-read restriction is an error, never a reason to redirect media elsewhere.

## Studio contract (v0.2.1 plugin API)

Use the existing authenticated, CSRF-protected `studio` JSON POST and existing context/controller token. `connect` and authorized `tick` responses omit `astra` for other models. For an eligible chat they include:

```json
{"astra":{"model":"gpt-6.3-astra","provider":"codex_oauth","enabled":true,"audio":true,"video":true,"max_bytes":4194304,"max_duration_ms":10000}}
```

An unsupported Astra configuration can instead return `{"astra":{"model":"gpt-6.3-astra","enabled":false,"audio":false,"video":false,"error":"…"}}`. Treat a missing or disabled capability as stop-and-discard. Do not queue, automatically send, or fall back to a text-only send of a media question.

On explicit Send, use one `astra_ask` instead of the ordinary text send. Echo the capability’s `provider` as a safety check, not a routing instruction. Agent Zero chooses the route from the active chat. The direct API example is:

```json
{
  "action":"astra_ask", "provider":"openai", "context":"current chat ID", "token":"current controller token",
  "piece":"current piece ID", "question":"What changes between the first and last bars?",
  "media":{
    "mime_type":"video/mp4", "audio":true, "video":true,
    "started_at_ms":1797000000000, "duration_ms":8000, "data_base64":"…"
  }
}
```

`started_at_ms` is epoch milliseconds; `duration_ms` is elapsed milliseconds (positive integers). Audio-only is `audio/webm,true,false`; silent video is `video/mp4,false,true`; combined is `video/mp4,true,true`. Send standard base64 without the URL prefix. No user-specified provider, endpoint, file reference, model, local path or token for another chat is accepted as authority. The Studio limits are **4 MiB binary and 10 seconds**, independent of the provider limits.

For `codex_oauth`, keep `audio`, `video`, `started_at_ms` and `duration_ms`. Replace `mime_type` and `data_base64` with `pcm_base64` (stereo signed 16-bit little-endian PCM, 48 kHz, empty string if silent) and `frames_base64` (a list of 768×432 RGB JPEGs at 500 ms intervals starting at zero, empty for audio only). The server checks audio length, frame count and combined size, decodes and re-encodes each frame with Agent Zero’s Pillow dependency, and builds the WAV header itself. No user-provided media URL is accepted.

`{"ok":true}` means dispatched to the active chat, **not** that OpenAI already processed the clip. `{"ok":false,"error":"…"}` before dispatch leaves the draft unsent; preserve the question and allow a new explicit attempt. Busy chats must finish first. Later failures appear in the chat; never automatically duplicate a submission. No other action attaches media.


## Handling and retention

- The server checks the active chat preset, Studio controller token/lease, project scope and current piece, rejects busy chats and validates the selected tracks and size. For **direct API** clips, `ffprobe` gets the clip over a restricted stdin pipe, a fixed demuxer, a five-second timeout and a 2,048-packet ceiling. It checks per-track packet times (including WebM without a declared duration), the 10-second maximum, a one-second elapsed-time tolerance and a 1920×1080 video ceiling. Studio never accepts an arbitrary URL, path or pre-existing Files ID as clip input.
- Only the question enters Agent Zero’s normal user-message UI, logs and history. The in-memory clip is bound to the server-generated message ID and exact chat, agent, controller and piece. It expires if unused after 60 seconds or the task ends. The `chat_model_call_before` extension consumes it once at the first foreground Responses turn. The bridge rechecks the actual provider, model, endpoint, active chat and session before upload and before inference. Changing settings or closing Studio cannot recall a request that has already reached OpenAI.
- The one-shot request uses the prepared local conversation, Studio context and Agent Zero function tools. It sends one non-streaming `store: false` Responses request, without a `previous_response_id`, arbitrary proxy, automatic retry or Chat fallback. Codex uses only Agent Zero’s authenticated local proxy, which streams upstream and returns the completed response. The model gets clip-relative timing, not the local capture timestamp. No clip or hosted-read result is placed into follow-up inputs. The question, ordinary tool calls, generated answers and any descriptions of the clip **are** normal chat content. Share a new clip for fresh listening or viewing. The model may inspect only parts of a video; missing read results do not establish coverage.
- The direct API MP4 upload requests `expires_after[anchor]=created_at` and `expires_after[seconds]=3600` as a backstop (Files create parameters in the OpenAI SDK). Studio attempts `DELETE /v1/files/{id}` in a cleanup block after success, rejection or cancellation. Unconfirmed deletion is reported in chat; a disrupted upload can leave a remote file until expiration. `store: false` does **not** imply zero retention. Only share material you are allowed to send to OpenAI; API usage and hosted processing can incur costs.

## Offline verification

At the assembled plugin root, run `python3 -B -m unittest discover -s tests/astra-backend -v` with FFmpeg (`ffmpeg`, `ffprobe`, libopus, libx264, AAC). Set `A0_ROOT` to an Agent Zero v3 source root to use its real Responses projection and result parser. Optionally set `ASTRA_CLIPS` to the synthetic export directory from `ASTRA_EXPORT_CLIPS=1` in `tests/astra-ui/browser.cjs`. The tests exercise the Studio API, session service, hook and media validation with an offline chat/HTTP double. The browser suite also checks all three Codex modes and provider changes. These checks neither require API keys nor establish live ChatGPT plan or API access.
