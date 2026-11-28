---
name: strudel-compose
description: "Compose complete Strudel pieces in Agent Zero’s shared editor."
license: GPL-3.0-only
tags: [strudel, music, strudel-studio]
triggers: ["compose","write music","make a beat","song","Strudel"]
metadata:
  source: vanities/toaster-strudel
  source-revision: 1b53c590b1d84e9eff2904cdd29dae1e719c7014
  adaptation: Agent Zero Strudel Studio
---

# strudel-compose

Read the [studio operation guide](../strudel-studio/references/operation-guide.md) before controlling the editor or audio. Use the `strudel_studio` tool; the live buffer and browser receipts are authoritative.

Start from the user's brief: musical role, energy, texture, duration and any parts to preserve. If the request is already concrete, compose; do not force a questionnaire. Read the active buffer and available sounds. Load only the craft skills needed for this piece.

Build a recognizable motif or rhythmic idea, then a complementary bass and a supporting texture. Give each voice a name (`$drums:`, `$bass:`, `$lead:`) so the studio mixer can address it. A named voice need not be a drum. Leave space; contrasting rhythm and register usually provide more separation than louder gain.

A dependable beginning, using bundled sounds:
```javascript
setcpm(112/4)
$drums: s("studio_bd*4, [~ studio_hh]*4").gain(.5)
$bass: n("0 ~ 0 3").scale("C2:minor").s("triangle").lpf(650).gain(.35)
$lead: n("0 2 ~ 4 3 ~ 2 ~").scale("C4:minor").s("sine").release(.25).gain(.2)
```
Develop the motif through rhythm, register, inversion, a contrasting answer, or a harmonic change. Use strudel-arrangement for a complete form and strudel-transitions for its seams. For requested duration, calculate cycles from BPM and beats/cycle, then choose a sensible phrase length.

Snapshot existing work before a substantial rewrite. Apply one revision-checked transaction. Playback requires the user's request or Auto-play edits; editing and saving do not prove sound. Save the verified final revision. Describe the musical choices and any remaining draft status without claiming that telemetry constitutes listening.

