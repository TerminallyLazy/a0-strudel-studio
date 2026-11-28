---
name: strudel-arrangement
description: "Turn Strudel loops into songs with sections, development, and clear returns."
license: GPL-3.0-only
tags: [strudel, music, strudel-studio]
triggers: ["arrangement","song structure","intro","chorus","breakdown","outro"]
metadata:
  source: vanities/toaster-strudel
  source-revision: 1b53c590b1d84e9eff2904cdd29dae1e719c7014
  adaptation: Agent Zero Strudel Studio
---

# strudel-arrangement

Read the [studio operation guide](../strudel-studio/references/operation-guide.md) before controlling the editor or audio. Use the `strudel_studio` tool; the live buffer and browser receipts are authoritative.

Give the listener an anchor and a reason to continue. Choose sections according to the brief: introduction, statement, contrast, return and ending are useful roles, not a mandatory pop form. Write a compact section map with cycle counts and one audible purpose per section.

Define reusable patterns, then arrange them:
```javascript
const pulse = s("studio_bd*4").gain(.4)
const melody = n("0 2 4 ~").scale("D4:minor").s("triangle").gain(.2)
$: arrange([4, pulse], [8, stack(pulse, melody)], [4, melody], [8, stack(pulse, melody)])
```
Check installed arrange semantics; an arrangement is a repeating pattern unless explicitly stopped or gated. Comments such as `// @cycles 8` do not schedule sections in this studio.

Think in several scales: small rhythmic change within a cycle, a phrase answer over a few cycles, and a larger change of register, harmony or instrumentation between sections. A returning hook can change accompaniment while preserving identity. Subtracting a layer can provide a stronger transition than adding one.

Do not spend the entire piece at maximum density. Compare the number of active roles, register, rhythm, brightness and effect tails across sections. Reserve something meaningful for the intended peak; ambient and groove-focused briefs may call for other arcs.

Duration in seconds equals cycles * beats/cycle * 60 / BPM at constant tempo. Keep form and duration distinct from rendering: the recorder starts when requested, not automatically at the beginning of the arrangement. See strudel-transitions for boundaries and strudel-test for evaluation.

