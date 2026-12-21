# ꩜ Strudel Studio for Agent Zero

Compose, perform, and record Strudel with Agent Zero in the same editor. The plugin includes a native Strudel/CodeMirror editor, a persistent conversation panel, and direct agent tools for the studio workflow.

## Install

Install the ZIP from [Releases](https://github.com/TerminallyLazy/a0-strudel-studio/releases) through Agent Zero’s Plugin Hub, or install from this repository URL, enable the plugin, then open **Strudel Studio** from the surface rail. The standard editor requires no terminal setup, extra service, global dependency install, or manual Execute step. The browser bundle and starter drums are included. Click **Enable audio** inside the editor once, then Play. Browsers require this real user gesture; Agent Zero cannot grant it.

Tested target: the Agent Zero v3 launcher image whose source is **pre-v3.3**, commit **8784d22052b930b7187cef0d6b29e54fd4cbc9bb**. This is not a claim of v2 or every v3 release compatibility. The runtime reports the non-PEP-440 tag `pre-v3.3`, which the Hub’s current version comparator cannot parse, so `a0_version` is deliberately omitted. Re-test against a stable release before broadening the support statement.

![Strudel Studio with the shared editor and Agent Zero conversation](docs/studio-wide.png)

## Optional Astra clips

Select `gpt-6.3-astra` in Responses mode and open **Astra clip** in the Agent Zero pane. Choose **Music**, **Music + video**, or **Video only**. Video shows visible editor lines and the live visualizer, not your screen. Review the preview for sensitive code, comments and URLs. Only **Send clip** shares the recording.

- **ChatGPT subscription:** Connect **Codex/ChatGPT Account** in Agent Zero’s OAuth Connections and select it for this chat. No OpenAI API key or server FFmpeg is needed. Codex receives the music as audio and the video as two frames per second. Your account must support Astra and the selected inputs.
- **OpenAI API:** Use a server-side API key and `ffprobe`. Video uses a temporary OpenAI Files upload.

Studio never switches between the two to retry a clip. See [setup, privacy, formats and limits](docs/astra-av.md).

## Work together

Keep the Agent Zero pane beside the editor, select a phrase and press **Ctrl/Cmd+Shift+A**, or use **Ask Agent Zero**. Messages use the current chat, selected model and profile. Example requests:

- “Make the bass warmer; preserve the drums and melody.”
- “Create and open a new broken-beat piece, then select its bass voice.”
- “Import this sample, chop it into eight slices, and keep a snapshot first.”
- “Show the function help, increase code size, and record eight cycles.”

While Agent Zero is working, the composer says **Queue**. Pending messages stay visible in the studio; choose **Send now** to deliver them during the current task, or remove an individual message. Conversation history remains visible through long tool runs.

Agent Zero reads the actual unsaved buffer and edits through revision-checked CodeMirror transactions. An agent patch is one undo step. Conflicts require a fresh read; stale commands cannot silently replace newer typing. **Auto-play edits** evaluates agent patches automatically when explicitly enabled. It requires Enable audio first, resets when the runtime reconnects or resets, and applies only to agent edits. Turning it off also prevents queued edits from auto-playing. Otherwise editing and playback are separate actions. Use Play/Update to evaluate the current draft; the UI marks changes waiting while an earlier revision plays.

The agent can create/open/duplicate/import/export/delete pieces, read and select code, apply patches, undo/redo, keep/restore/queue scenes, inspect/import/audition sounds, control tempo and master/voice levels, mute/solo, record, change editor preferences and visuals, navigate workspace panels, and reset the runtime. See the [operation guide](skills/strudel-studio/references/operation-guide.md) for arguments and receipts. File imports use explicitly selected framework-accessible paths; the music iframe has no filesystem access.

## Included studio

- Strudel syntax highlighting, completion, active-event highlights, search, selection and editor history.
- BPM and beats-per-cycle controls that safely recognize literal tempo declarations; dynamic tempo stays in code.
- Named-voice mute, solo and level controls; master level; Stop and Panic.
- Piece library, three starter pieces, snippets/favorites, snapshots and a code-difference preview.
- Searchable installed-version function help plus the official [reference](https://strudel.cc/reference/).
- Scope, spectrum and piano roll; persistent theme, code size and wrapping preferences.
- Local samples and optional HTTPS JSON-bank imports. WAV, MP3, Ogg and FLAC decoding depends on the browser. Limits: 12 MB per asset, 32 MB per piece, 64 assets; a manifest imports at most 32 files. HTTPS imports require CORS and omit credentials. Bank arrays become explicit names such as `bank_0`.
- Stereo PCM16 WAV recording from the actual master output, with duration, sample-rate, peak and clipping metadata. Choose a fixed number of cycles or manual stop, up to ten minutes.
- Code export and portable project JSON containing code, saved version, snapshots and imported sample bytes/provenance.
- **27 discoverable Agent Zero skills:** all 23 Toaster Strudel craft skills, style-bonobo, turn-the-crank, the studio operating guide, and the Koala companion skill. [Coverage and sources](skills/strudel-studio/references/coverage.md) · [Workshop path](skills/strudel-studio/references/workshop.md).

## Optional Koala Sampler

Open **Library → Koala** to prepare a sample handoff in the conversation. Keep a finished short recording as a sample, or choose imported audio. Agent Zero uses `koala_send` to copy the audio into a new file under `Strudel Studio/` in the connected host folder, then its standard native Computer Use tool to load and edit a pad in Koala. Transfer receipts include a SHA-256; a transfer alone does not establish that Koala loaded it.

Export edited pads or sequences from Koala as WAV into the exposed host folder, then use `koala_import` with the relative path and a sample name to bring them into the active studio piece. The normal 12 MB per-sample limit applies. Larger recordings remain available as browser downloads.

This reuses A0 Launcher/CLI file and Computer Use capabilities. It starts no new host service, changes no host grants, and does not require host shell access. Missing capabilities produce an actionable error. The [Koala skill](skills/koala-sampler/SKILL.md) covers the native workflow, preserving existing songs, and distinguishing transfer, pad import, playback and listening.

## Persistence and recovery

Music is stored outside replaceable plugin code in `usr/strudel_studio/<scope>/`. A project shares a music scope; ordinary chats have separate scopes. Drafts are saved independently of the explicit saved version, with a browser recovery copy. Export before deleting a piece. The delete action requires the exact title/revision and a different piece to be active. Plugin update, disable and uninstall preserve music; exports remain separate from piece deletion.

Closing the studio stops its runtime. Moving between docked and expanded canvas layouts retains the same iframe where the framework supports retained moves. Disable invalidates sessions; an open browser stops on its next check-in. Reconnect restores drafts without starting playback. Another browser must explicitly take control. Panic rebuilds the frame, retains the draft and requires a new audio gesture.

## Limits

MIDI hardware support is deferred to a future update. Hydra and KabelSalat graph synthesis are outside this plugin’s current scope. The excluded KabelSalat component also has an unresolved inherited-license question; ordinary SuperDough audio is rebuilt from included source. See [dependency scope](docs/dependency-scope.md). These features are not available in this release. General MIDI soundfonts, Dirt/VCSL/community banks, remote scripts and the upstream Toaster player’s private rendering/analysis tools are not preloaded. Use actual loaded sound names and explicit imports.

Recording starts at the current moment. Fixed-cycle duration is converted to frames using tempo at the start; subsequent tempo changes do not change that frame limit. Next-cycle scene changes use the browser visual update loop and are not sample-accurate or crossfaded; use Strudel `arrange` for repeatable musical form. Mixer mute/solo/level settings are temporary performance state; put durable settings in the code.

Pattern JavaScript runs in an opaque-origin sandboxed iframe with scripts allowed and same-origin access withheld. CSP blocks network connections except data/blob resources. A typed private MessageChannel connects the frame to a thin authenticated parent adapter; no credentials enter the frame. This contains page privileges, but it is not a CPU/memory quota: arbitrary synchronous JavaScript can stall a browser thread. Avoid unbounded loops. Playback receipts and meters do not establish that the agent listened or judged the music.

## Build and verification

From a standalone checkout, using Python 3.12+ and Node 20+:

```sh
python3 scripts/generate_samples.py
cd frontend
npm ci --ignore-scripts
npm run build
cd ..
python3 scripts/generate_reference.py
python3 scripts/package_sources.py
```

These are developer build commands, not installation steps for users. All npm versions/integrities are pinned. Python integration uses the Agent Zero framework runtime and its standard library, without added Python packages. The build includes exact dependency sources/license files in `vendor/bundled-dependency-sources.tar.gz`, inventory in `THIRD_PARTY_INVENTORY.json`, and build metadata in `webui/dist/build-meta.json`.

Run focused backend checks in Agent Zero’s framework environment, from its installation root:

```sh
python -m unittest discover -s usr/plugins/strudel_studio/tests -v
```

See [acceptance evidence](docs/acceptance.md) for the checks performed and their limits, and [review resolutions](docs/validation-review.md) for the changes following the framework validator review. Source and release downloads are maintained in [this repository](https://github.com/TerminallyLazy/a0-strudel-studio). Plugin Hub catalog inclusion is subject to the separate [Plugin Index contribution process](https://github.com/agent0ai/a0-plugins#submitting-a-plugin-pull-request).

## License and attribution

Plugin: **AGPL-3.0-or-later**. Root `LICENSE`, corresponding source/build instructions and `THIRD_PARTY_NOTICES` are included. Strudel/SuperDough and other dependencies retain their upstream notices. The starter drums are original deterministic synthesis under AGPL-3.0-or-later. Adapted Toaster Strudel skill texts are GPL-3.0-only with [attribution](skills/ATTRIBUTION.md); no private tracks, personal logs or transcribed copyrighted melodies are bundled. Imported user samples retain their own rights and provenance.
