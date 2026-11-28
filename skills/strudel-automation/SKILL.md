---
name: strudel-automation
description: "Animate Strudel parameters with bounded signals, events, envelopes, and section changes."
license: GPL-3.0-only
tags: [strudel, music, strudel-studio]
triggers: ["automation","LFO","modulation","filter sweep","ramp","sine","perlin"]
metadata:
  source: vanities/toaster-strudel
  source-revision: 1b53c590b1d84e9eff2904cdd29dae1e719c7014
  adaptation: Agent Zero Strudel Studio
---

# strudel-automation

Read the [studio operation guide](../strudel-studio/references/operation-guide.md) before controlling the editor or audio. Use the `strudel_studio` tool; the live buffer and browser receipts are authoritative.

Define the timescale and target: within one note, across a rhythmic phrase, or through an entire section. Use envelopes for per-note motion; pattern parameter values or continuous signals for recurring motion; explicit section patterns for repeatable form.

```javascript
note("c3 eb3 g3 bb3").s("sawtooth")
  .lpf(sine.range(350,1800).slow(8)).gain(.15)
```
A periodic sine sweeps up and down. Slowing it to eight cycles does not guarantee a monotonic transition or a particular endpoint at a section boundary. For a rise with an exact endpoint, select an explicit bounded ramp/time mapping after checking installed functions, or use step values over known sections.

`range` maps a signal's range; `segment` samples continuous values into events. Parameter sampling may happen at event onset rather than continuously throughout a sustained note. Use the documented envelope/audio modulation controls when continuous within-note changes are required.

Match units: pattern offsets and slow/fast use cycles, envelope/delay controls often use seconds, filter cutoff uses Hz, pan is generally normalized. Inspect the relevant help entry rather than assuming all controls use 0–1.

Limit ranges before modulating resonance, feedback, distortion or rate. Keep a stable element so motion can be perceived. Correlated movement can make a section cohere; independent random motion can diffuse focus. Use deliberate seeds or deterministic patterns for a repeatable arrangement. Compare the beginning, midpoint and boundary, and test after tempo changes when literal seconds are used.

