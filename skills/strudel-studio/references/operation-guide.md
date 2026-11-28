# Shared studio operation guide

## Read, edit, verify

The `strudel_studio` tool runs in the chat bound to the open studio. Do not modify its live buffer through filesystem writes. Start with `{"action":"read"}`; the response includes code, id, title, revision, hash, selection, sounds, voices, playback state and capability flags. `status` is a compact alternative. `read` with an explicit piece ID can inspect a saved/offline piece.

Use `apply_patch` with current revision and optional content hash:
```json
{"action":"apply_patch","revision":4,"changes":[{"from":20,"to":23,"insert":"750"}]}
```
Offsets are zero-based UTF-16 code units, like JavaScript string length, not Python character count. Changes are ordered, non-overlapping ranges in the original buffer. Multiple changes are one undo transaction. Python offset calculation, if needed, is `len(prefix.encode("utf-16-le")) // 2`. Snapshot before a major transformation. Preserve unrequested voices.

On REVISION_CONFLICT, read again and recompute the intended change. Do not force old offsets. On a timeout, read state before retrying: a missing acknowledgement does not establish whether the action happened. Commands expire and are scoped to a controller epoch and piece. Another tab/controller requires explicit takeover.

After applying, inspect the browser receipt. Read again when needed to confirm code and revision. Evaluate only when playback is requested or Auto-play edits is enabled. Save with that exact revision. Separate drafted, evaluated, playing, recorded and actually heard in your report.

## Actions

| Action | Arguments and result |
| --- | --- |
| status / read / sounds | Optional piece ID for read. Sounds lists the actual registry. |
| help | query: function name or concept. Returns bounded installed-version help; examples may need imported sounds. |
| list | Lists pieces in the current chat/project scope. |
| create | title, code. Creates and opens a piece; open:false saves in the library without switching. |
| open | piece: existing piece ID. Stops playback, preserves the current draft and opens the target. |
| import_project | path: explicitly selected absolute .strudel/.js/.txt or portable .json file, optional open:false. |
| import_samples | url: public HTTPS JSON manifest, or files:[{path,name,source?,license?}] for explicitly selected audio files accessible in the framework. Same audio limits apply. Never scan unrelated paths. |
| preferences | theme dark/light, fontSize 12–24, wrap boolean. |
| workspace | panel pieces/sounds/scenes/help/koala/chat/editor/settings, optional query. |
| visual | mode scope/spectrum/piano. |
| download | format code/project, triggers a browser download of the current piece. |
| panic | Recreates the frame, recovers the draft, requires a new audio gesture. |
| live_assist | enabled boolean. Change only when the user requests it. |
| apply_patch | revision, optional hash, changes: [{from,to,insert}]. |
| evaluate | revision. User must first click Enable audio in the editor. |
| stop / undo / redo | Browser transport or editor-history action. |
| select | revision, from, to. Selects a UTF-16 range in the editor. |
| save | revision, optional title or piece. Preserves the current draft as its saved version. |
| snapshot | title, optional piece. Keeps a code version. |
| restore | revision, snapshot ID. Restores snapshot code as one revision-safe edit. |
| duplicate | Optional piece. Creates a separate copy including assets and snapshots; opens by default, or open:false. |
| delete | piece, revision, confirm_title. Only on an explicit deletion request; open another piece first. Deletes code, snapshots and owned samples. Exports remain separate. |
| export | Optional piece. Writes a portable project under the plugin-owned exports directory; returns its path and size, never binary data in chat. |
| tempo | revision, bpm (20–300), beatsPerCycle (1–16). Only rewrites a supported literal top-level tempo declaration; dynamic code requires a deliberate source edit. |
| level | value: 0–1, master output level. |
| voices | No operation to inspect; operation mute or solo with exact voice name toggles it; operation level uses voice and value 0–1. |
| audition | sound: exact loaded name, plays a short preview after audio unlock. |
| record | operation start with cycles 0–256 (0 until stopped, maximum ten minutes), or operation stop. Completion metadata is in status/read recordingInfo. |
| keep_recording | Optional name; save the latest finished WAV as a sample (up to 12 MB). |
| koala_send | asset ID or name, optional piece; transfer audio through the existing Host Files provider and return a verified host path. Load koala-sampler for the separate native import step. |
| koala_import | path relative to the connected host folder, name, optional license; import selected exported audio and refresh the browser registry. |
| scene | revision, snapshot ID. Queues the saved code for the next cycle; edit before the boundary cancels it. |

New pieces open by default; open activates an existing library piece, and apply_patch changes the current buffer. Acknowledged switching cancels queued edits for the old piece. Agent and human operations use the same editor. Master/mute/solo controls are temporary performance state; make durable musical settings explicit in code.

## Timing and rendering

At B beats/cycle: cps = BPM / (60 * B), cycles/minute = BPM / B. A cycle lasts 60 * B / BPM seconds. Mini notation divides cycles; nested sequences, alternating cycles and weighted steps differ. `late/early` are cycle offsets; envelopes and delaytime use their documented units, often seconds.

Recording captures the live master as stereo PCM16 WAV at the browser AudioContext sample rate. A fixed cycle count becomes an exact frame limit using tempo when recording starts; it does not realign to a downbeat or adapt to later tempo changes. Start at the intended point. Finishing or stopping captures the current take; the UI downloads it. The tool initially receives metadata, not a fabricated filesystem path. Use keep_recording to persist a short take as an asset before koala_send. Peak/clipping statistics are not LUFS, true peak or an aesthetic judgment.

Next-cycle scenes are applied by a browser visual update loop and may arrive tens of milliseconds after the boundary. Use pattern-level arrange for precise repeatable form. Comments do not schedule sections and the studio does not implement automatic crossfades.

## Sounds and capabilities

Read sounds before choosing names. Bundled drums are studio_bd, studio_sd and studio_hh. Synth/ZZFX names come from the registry. The upstream Toaster player has different preloaded banks; never assume Dirt, VCSL, GM, shabda or community packs are present.

The editor is an opaque-origin iframe without parent DOM/cookies or general network access. Import audio through the parent Sounds UI or import_samples tool; neither grants filesystem/network access to pattern code. WAV, MP3, Ogg and FLAC are supported subject to browser decoding. Limits are 12 MB per asset, 32 MB per piece and 64 assets. HTTPS manifest imports require CORS and do not send credentials. Imported bank arrays become explicit numbered sound names; use those returned names. Project JSON includes bytes and metadata; .strudel export includes only code.

Inspect capabilities for hardware/visual functions. MIDI device access, Hydra and optional KabelSalat graph synthesis are unavailable in this build and must not be advertised as operational. The installed runtime includes scope, spectrum and piano roll. Do not fetch or execute remote scripts to work around isolation.

Use the visible Panic button to rebuild an unresponsive runtime while preserving its draft. Main-thread infinite loops are not safely preempted by this sandbox; do not deliberately generate unbounded JavaScript. Browser audio permissions cannot be granted by the agent.


Auto-play edits requires an unlocked audio context and resets on reconnect/Panic. It evaluates only agent patches, not ordinary typing. An applied patch may return playback_error separately: preserve the applied edit and diagnose playback rather than reapplying it.
