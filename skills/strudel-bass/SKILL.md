---
name: strudel-bass
description: "Write Strudel bass lines with low-end weight, articulation, and clear kick interplay."
license: GPL-3.0-only
tags: [strudel, music, strudel-studio]
triggers: ["bass","sub","808","reese","acid bass","walking bass","weak bass"]
metadata:
  source: vanities/toaster-strudel
  source-revision: 1b53c590b1d84e9eff2904cdd29dae1e719c7014
  adaptation: Agent Zero Strudel Studio
---

# strudel-bass

Read the [studio operation guide](../strudel-studio/references/operation-guide.md) before controlling the editor or audio. Use the `strudel_studio` tool; the live buffer and browser receipts are authoritative.

Treat bass as both rhythm and harmonic foundation. Read the kick, chord roots and melody before adding notes. Choose a role: sparse sub, offbeat pulse, melodic hook, walking line, acid sequence or moving mid-bass.

A pure sine may disappear on small speakers. Add useful harmonics with a triangle, a filtered richer waveform, moderate FM, or a quieter octave layer instead of only increasing volume. These are choices to audition, not universal rules about which instrument must be used.
```javascript
$bass: n("0 ~ 0 3 ~ 4 ~ 2").scale("C2:minor").s("triangle")
  .lpf(650).attack(.01).release(.15).gain(.3)
```
Keep sub notes and decay from masking the kick. First make space rhythmically; then adjust envelopes, register and level. Orbit ducking can provide additional separation when supported; use installed help for `duckorbit`, `duckattack` and `duckdepth`. Centered pan is not a guarantee that a stereo sample has been summed to mono.

For 808-like material, use a tuned low oscillator, a controlled pitch or amplitude envelope and enough harmonics for the intended playback system. For acid, combine a short resonant filter envelope with accents. For Reese character, use closely spaced oscillator pitches at restrained level and keep a separate clean low component only if it improves the result. For walking bass, connect chord tones with directional passing notes.

Avoid forcing a second layer where one works. Check overlapping notes, phase or cancellation in layered material, and peak headroom. Bass that feels weak may have a rhythmic or register problem rather than an EQ problem. Read strudel-sound-design and strudel-mixing for the relevant mechanics.

