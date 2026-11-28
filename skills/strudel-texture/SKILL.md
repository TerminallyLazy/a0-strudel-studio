---
name: strudel-texture
description: "Create Strudel depth with sparse layers, drones, noise, space, and microvariation."
license: GPL-3.0-only
tags: [strudel, music, strudel-studio]
triggers: ["texture","ambient","drone","atmosphere","depth","soundscape"]
metadata:
  source: vanities/toaster-strudel
  source-revision: 1b53c590b1d84e9eff2904cdd29dae1e719c7014
  adaptation: Agent Zero Strudel Studio
---

# strudel-texture

Read the [studio operation guide](../strudel-studio/references/operation-guide.md) before controlling the editor or audio. Use the `strudel_studio` tool; the live buffer and browser receipts are authoritative.

Decide what the texture contributes: physical space, movement, harmonic support, unease, warmth or contrast. Keep it subordinate when a hook or spoken element needs attention.

Build complementary foreground, middle and background roles. Separate them with register, articulation, density and ambience rather than simply stacking full-range pads. Long envelopes and sustained notes can bridge sparse material, but overlapping releases increase density and peaks.

For a quiet harmonic bed, begin with a low-level oscillator and restrained motion:
```javascript
note("<c3 eb3 g3 bb3>/4").s("sine").attack(.5).release(1.2)
  .gain(.08).room(.35)
```
Noise needs filtering and a musical purpose. Slow cutoff/pan movement, small timbral variation and occasional gaps can create depth. Check loaded names before choosing white/pink/brown noise or acoustic textures.

Granular or chopped samples can suggest a place or instrument without becoming the foreground. Use strudel-sampling for source-region, rate and click management. A slowed sample changes pitch unless a genuine time-stretch process is used; this studio does not provide PaulStretch merely because the upstream skill mentions it.

Avoid confusing constant variation with development. Reserve a texture change for a meaningful section, and leave a dry or stable anchor to reveal the space around it. Listen for masking of bass fundamentals, intelligibility and transient attack. Compare removing the layer; if nothing important is lost, simplify it.

