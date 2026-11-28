---
name: strudel-harmony
description: "Write Strudel scales, chords, voicings, and harmonic movement."
license: GPL-3.0-only
tags: [strudel, music, strudel-studio]
triggers: ["harmony","chords","scale","key","voicing","progression"]
metadata:
  source: vanities/toaster-strudel
  source-revision: 1b53c590b1d84e9eff2904cdd29dae1e719c7014
  adaptation: Agent Zero Strudel Studio
---

# strudel-harmony

Read the [studio operation guide](../strudel-studio/references/operation-guide.md) before controlling the editor or audio. Use the `strudel_studio` tool; the live buffer and browser receipts are authoritative.

Read the current pitches, scale, bass and tonal center before reharmonizing. Ask only if the intended harmonic direction is genuinely ambiguous. Keep the melody's important notes and the user's favored hook when requested.

Use scale degrees for transposable material:
```javascript
n("0 2 4 6").scale("D4:minor").s("triangle").gain(.2)
note("<[d3,f3,a3] [bb2,d3,f3] [g2,bb2,d3] [a2,c3,e3]>").s("sine").slow(2).gain(.15)
```
Brackets and commas have distinct rhythmic and simultaneous meanings. Check actual event pitches rather than assuming a string is a chord.

Move from a tonal center to a small progression, then choose voicings. Keep low registers less crowded; distribute chord tones above the bass. Reuse common tones, prefer small movements in inner voices, and use inversions to shape the bass line intentionally. Extensions, suspended chords, modal mixture and pedal points can add color without changing every chord.

For `chord`, `voicing`, `rootNotes`, `anchor`, or `mode` helpers, consult installed tonal help and verify the output. Do not assume an arbitrary chord spelling is accepted. A stable explicit-note voicing is a good fallback.

Contrast consonance and tension in context; major does not invariably mean happy and minor does not invariably mean sad. Harmonic rhythm, register, timbre and dynamics alter the effect. Use strudel-emotion for a brief-driven treatment, strudel-bass for foundation, and strudel-melody for voice leading against the chords.

