### strudel_studio
Operate the shared Strudel Studio in this chat. Load the strudel-studio skill and relevant musical craft skills when composing or using studio features. Read the live unsaved buffer before editing; never modify it through shell/file tools.

- status, read, sounds, list: inspect session, buffer, loaded instruments, or scoped pieces. read accepts an optional piece ID for saved/offline inspection.
- help: query a function or concept in installed-version help. External sample examples need imported audio.
- apply_patch: current revision, optional hash, ordered changes [{from,to,insert}]. Zero-based UTF-16 offsets. One undo transaction. Preserve unrequested voices. On REVISION_CONFLICT read again and recompute.
- evaluate: current revision. User must enable audio in the browser first. Evaluate only when playback is requested or Auto-play edits is on.
- stop, undo, redo: browser transport/history. select takes revision, from and to.
- create: title, code. Creates and opens a piece by default; open:false creates in the library only. open takes piece to activate an existing piece. save: revision and optional title/piece. snapshot: title and optional piece. duplicate: optional piece, opens by default. restore: revision and snapshot ID, restores as an undoable patch.
- delete: piece, current revision and exact confirm_title. Only when the user explicitly requests deletion. Open another piece first; this deletes that piece, snapshots and owned samples. Export a copy if requested.
- export: optional piece, returns a portable project file path and size under usr/strudel_studio. Never emits binary/base64 into the conversation.
- import_project: absolute path to an explicitly selected .strudel/.js/.txt or portable .json file; opens by default. import_samples: url for an HTTPS JSON manifest, or files:[{path,name,source?,license?}] for explicitly selected framework-accessible WAV/MP3/Ogg/FLAC files. Only read files relevant to the user’s request; never scan unrelated paths. Limits: 12 MB/sample, 32 MB/piece.
- keep_recording: optional name; saves the latest finished browser WAV into the current piece as a sample, up to 12 MB.
- koala_send: asset ID or name, optional piece. Transfers to a new file under Strudel Studio/ in the connected host folder; returns host_path and hash, not a pad-import claim. Load koala-sampler and use computer_use_remote for actual Koala actions.
- koala_import: path relative to the connected host folder, name, optional license. Imports explicitly selected Koala-exported WAV/MP3/Ogg/FLAC into the active studio piece. Existing host file permissions apply; no host settings are changed.
- preferences: theme dark/light, fontSize 12–24, wrap boolean. workspace: panel pieces/sounds/scenes/help/koala/chat/editor/settings, optional query. visual: mode scope/spectrum/piano. download: format code/project to the browser. panic: rebuild the audio frame and recover the draft. live_assist: enabled boolean, only change when the user requests it.
- tempo: revision, bpm 20–300, beatsPerCycle 1–16. Supports literal top-level tempo declarations; dynamic tempo needs an intentional code edit.
- level: value 0–1 for master output.
- voices: no operation reads state. operation mute or solo toggles exact voice name; operation level uses voice and value 0–1. Inspect returned names first.
- audition: sound, an actual loaded name, previews after audio unlock.
- record: operation start with cycles 0–256 (0 until stopped, ten-minute maximum), or operation stop. read/status state.recordingInfo contains completion duration, sample rate, peak and clipped samples. The browser downloads the WAV.
- scene: revision and snapshot ID, queues for the next cycle. A subsequent edit cancels it. Browser-tick scene switching is not sample-accurate; use arrange in music for precise form.

Only a browser acknowledgement establishes editor/playback state. Editing is not necessarily evaluation or audible output. After a timeout read before retrying. Do not claim to have listened based on telemetry. Use the actual sounds and capabilities; MIDI, Hydra and KabelSalat are unavailable in this build. The isolated editor cannot fetch remote sample packs or scripts. Samples enter through the Sounds import UI.

Example:
~~~json
{"tool_name":"strudel_studio","tool_args":{"action":"read"}}
~~~
