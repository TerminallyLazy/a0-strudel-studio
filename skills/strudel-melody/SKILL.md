---
name: strudel-melody
description: "Develop memorable Strudel motifs, phrasing, contour, and countermelody."
license: GPL-3.0-only
tags: [strudel, music, strudel-studio]
triggers: ["melody","hook","motif","countermelody","lead","earworm"]
metadata:
  source: vanities/toaster-strudel
  source-revision: 1b53c590b1d84e9eff2904cdd29dae1e719c7014
  adaptation: Agent Zero Strudel Studio
---

# strudel-melody

Read the [studio operation guide](../strudel-studio/references/operation-guide.md) before controlling the editor or audio. Use the `strudel_studio` tool; the live buffer and browser receipts are authoritative.

Identify the role: hook, accompaniment, answer, improvisation or texture. Preserve a requested motif's distinctive rhythm and contour. A short strong phrase usually gives more room for development than a constant stream of unrelated notes.

Start with a limited pitch set, rhythmic identity and rests:
```javascript
n("0 ~ 2 4 ~ 3 2 ~").scale("A4:minor:pentatonic").s("triangle").gain(.2)
```
Test the phrase over its bass and harmony. Emphasize chord tones where stability is wanted and place passing or neighboring notes where they can resolve. A leap can be answered by stepwise motion; repeated pitches with changing rhythm can carry a hook.

Develop one property at a time: rhythmic displacement, a changed final note, sequence, inversion, register, augmentation or fragmentation. Altering every property simultaneously loses the reference point. Use call-and-response, leaving gaps for the answering voice. Countermelody should differ in rhythm, register or contour and should yield to the main phrase.

Keep humanization controlled: small gain and timing changes can distinguish accents, but arbitrary pitch or timing randomness is not phrasing. Articulation through attack, release, legato and rests often matters as much as notes.

For an entire track, put the motif into a clear section arc rather than simply repeating it louder. Report whether the result was only written, evaluated, or actually auditioned; do not claim a hummable or satisfying result solely from a successful parse.

