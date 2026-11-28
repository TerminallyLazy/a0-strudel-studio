---
name: strudel-effects
description: "Apply Strudel filters, delay, reverb, distortion, modulation, and spatial effects."
license: GPL-3.0-only
tags: [strudel, music, strudel-studio]
triggers: ["effects","reverb","delay","filter","distortion","phaser","crusher"]
metadata:
  source: vanities/toaster-strudel
  source-revision: 1b53c590b1d84e9eff2904cdd29dae1e719c7014
  adaptation: Agent Zero Strudel Studio
---

# strudel-effects

Read the [studio operation guide](../strudel-studio/references/operation-guide.md) before controlling the editor or audio. Use the `strudel_studio` tool; the live buffer and browser receipts are authoritative.

Identify the problem or desired gesture before adding an effect. Use a dry reference and moderate settings. The installed help is authoritative for names and units; use `help` for unfamiliar controls.

Treat effect families deliberately:
- Filters (`lpf`, `hpf`, `bpf`, resonance and filter envelopes) shape spectral space.
- Delay amount, `delaytime` and feedback control echoes. Delay time is in seconds; rhythmic time at constant BPM is 60/BPM times the beat fraction.
- `room` and associated room controls provide ambience. A long tail can blur both harmony and rhythm.
- Distortion, shaping, crushing and coarse sample-rate effects alter harmonics and often peaks; lower the input/voice level and compare.
- Pan, phaser, tremolo and related modulation add motion; check actual supported arguments.

```javascript
note("c4 ~ eb4 g4").s("triangle").gain(.18)
  .lpf(1800).delay(.2).delaytime(.267857).delayfeedback(.3).room(.15)
```
The example delay is about an eighth note at 112 BPM. A tempo change does not make a literal delay time follow BPM automatically.

Strudel setters configure event parameters consumed by its audio graph. Writing `.lpf(...).distort(...)` versus reversing their textual order does not necessarily create a different serial signal chain. Consult the pinned implementation before making routing claims.

Use separate named voices/orbits only when they serve independent control or documented shared processing. Prevent runaway feedback and very high resonance. Snapshot before a large processing pass, then compare at similar loudness. Use strudel-mixing for context and strudel-automation for evolving effects.

