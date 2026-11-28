---
name: strudel-sound-design
description: "Design Strudel synth timbres with envelopes, filters, FM, noise, and layering."
license: GPL-3.0-only
tags: [strudel, music, strudel-studio]
triggers: ["sound design","synthesis","FM","oscillator","envelope","pad","pluck"]
metadata:
  source: vanities/toaster-strudel
  source-revision: 1b53c590b1d84e9eff2904cdd29dae1e719c7014
  adaptation: Agent Zero Strudel Studio
---

# strudel-sound-design

Read the [studio operation guide](../strudel-studio/references/operation-guide.md) before controlling the editor or audio. Use the `strudel_studio` tool; the live buffer and browser receipts are authoritative.

Choose an audible target before choosing functions: soft pluck, hollow bass, glassy bell, noisy attack, slow pad or aggressive lead. Start with an available oscillator at low gain and change one synthesis dimension at a time.

Waveforms provide different harmonic starting points. Shape amplitude with attack, decay, sustain and release. Short attacks articulate; long attacks soften onsets; excessive release overlaps events. Event duration, legato and the envelope interact, so test at the piece's actual tempo.

For subtractive synthesis, set a low-pass cutoff and moderate resonance, then add an envelope or slow modulation. For FM, inspect installed `fm`, `fmh` and FM-envelope controls. Modulation depth changes brightness and can raise peaks; non-integer ratios often produce less harmonic spectra. Do not substitute an invented glide method for a documented pitch slide.

```javascript
note("c3 eb3 g3 bb3").s("sawtooth")
  .lpf(700).lpenv(2).attack(.01).decay(.15).sustain(.15).release(.2).gain(.16)
```
Layer only complementary roles: attack/body/tail, low foundation/upper harmonics, or dry center/diffuse texture. Avoid identical full-range layers that merely add level. Detuning and stereo processing should serve the source; check the low end when spreading it.

Soundfont and sample instruments are not automatically loaded. Use strudel-sample-library for real availability and strudel-sampling for imported material. For modulation and signal shaping, use strudel-automation and strudel-effects. Recheck the full mix after designing in solo; a sound that impresses alone may mask the hook.

