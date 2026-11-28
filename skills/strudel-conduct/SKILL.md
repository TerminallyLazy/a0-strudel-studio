---
name: strudel-conduct
description: "Conduct named voices, scenes, and live performance in Strudel Studio."
license: GPL-3.0-only
tags: [strudel, music, strudel-studio]
triggers: ["conduct","live coding","perform","mute","solo","scenes"]
metadata:
  source: vanities/toaster-strudel
  source-revision: 1b53c590b1d84e9eff2904cdd29dae1e719c7014
  adaptation: Agent Zero Strudel Studio
---

# strudel-conduct

Read the [studio operation guide](../strudel-studio/references/operation-guide.md) before controlling the editor or audio. Use the `strudel_studio` tool; the live buffer and browser receipts are authoritative.

Read the editor and performance state first. Distinguish the code draft from the evaluated revision. Named `$voice:` patterns populate the mixer after evaluation; names come from the returned voice list, not guessed labels.

Use the tool's voices operation to mute, solo, or adjust one voice without changing its source. These are performance controls, reset when a different piece is loaded. Muting suppresses future events; already sounding notes and effect tails may decay. Use stop for the transport and the visible Panic button for frame recovery. Master level is independent of per-pattern gain.

Plan a performance as a small set of intentional changes: introduce a layer, thin the drums, move the lead up an octave, open a filter, then return to an anchor. Keep a recognizable pulse while changing another dimension. Snapshot valuable states with descriptive names.

A scene command queues a stored snapshot for the next cycle and is cancelled if the editor changes before it applies. The UI performs this on its visual update tick; it is not sample-accurate scheduling or crossfading. For repeatable song timing, write `arrange([cycles, pattern], ...)` in the music itself. Snapshot switching replaces the buffer in one undoable change.

Use selection-aware edits and leave the user's other voices intact. Read after an operation to establish the actual revision and playback state. Do not reissue a timed-out mutation blindly. Hardware MIDI and Hydra require an advertised capability; do not invent support.

