---
name: strudel-mixing
description: "Balance Strudel voices, headroom, frequency space, stereo image, and effects."
license: GPL-3.0-only
tags: [strudel, music, strudel-studio]
triggers: ["mixing","mix","muddy","clipping","sidechain","gain","mastering"]
metadata:
  source: vanities/toaster-strudel
  source-revision: 1b53c590b1d84e9eff2904cdd29dae1e719c7014
  adaptation: Agent Zero Strudel Studio
---

# strudel-mixing

Read the [studio operation guide](../strudel-studio/references/operation-guide.md) before controlling the editor or audio. Use the `strudel_studio` tool; the live buffer and browser receipts are authoritative.

Read all named voices and identify their musical priorities. Begin with source selection, register, rhythm and envelopes. Mixing cannot reliably rescue every competing part by EQ alone.

Set conservative per-voice gains, then bring parts in around the lead role. Avoid applying a final gain setter to a stack if it replaces carefully balanced event gains. The studio master is the overall output control. Mixer levels multiply named-voice event gains and are temporary performance settings; write lasting changes into source.

Separate bass and kick through timing, decay and register before more processing. Use filters where a voice has unnecessary energy; excessive high-pass filtering can remove intended body. Keep ambience low enough that phrase endings remain readable. Shared orbit processing and sidechain-style ducking require documented orbit/control semantics.

Check the mix in context and, when possible, at matched loudness and on the intended playback system. A centered pan value does not automatically sum a stereo sample to mono. Wide modulation in low layers can produce cancellation; assess rather than invoking a fixed law.

Peak and clipped-sample counts catch technical problems but do not measure musical quality or loudness perception. The WAV receipt reports raw peak and counts samples exceeding full scale before PCM clipping; it is not a LUFS or true-peak mastering report. Lower levels and re-record the exact final revision if clipping occurs.

Use short sections for diagnosis, then check transitions and the busiest section. Preserve useful dynamics. State precisely what was measured, what was actually heard, and what remains dependent on user audition.

