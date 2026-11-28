---
name: strudel-pro-tips
description: "Use reliable Strudel idioms and avoid timing, gain, and sample pitfalls."
license: GPL-3.0-only
tags: [strudel, music, strudel-studio]
triggers: ["Strudel tips","best practices","patterns","cycles","debug Strudel"]
metadata:
  source: vanities/toaster-strudel
  source-revision: 1b53c590b1d84e9eff2904cdd29dae1e719c7014
  adaptation: Agent Zero Strudel Studio
---

# strudel-pro-tips

Read the [studio operation guide](../strudel-studio/references/operation-guide.md) before controlling the editor or audio. Use the `strudel_studio` tool; the live buffer and browser receipts are authoritative.

Use these checks before elaborate fixes:

- At B beats/cycle, `cps = BPM / (60 * B)`; `setcpm(BPM/B)` uses cycles per minute. At four beats/cycle, 0.5 cps is 120 BPM.
- Mini notation divides a cycle: spaces sequence, commas layer, brackets subdivide, angle brackets alternate cycles, `~` rests, `*n` speeds a pattern, `/n` slows it. Weighting `@` and replication `!` are different; check the reference before mixing them.
- A named `$bass:` block is independently controllable. `stack(a,b)` combines patterns; a final `.gain(x)` sets event gain across the result and can overwrite deliberate layer levels. Use the studio master for overall loudness.
- Choose `n(...).scale("C4:minor")` for scale degrees, `note(...)` for explicit pitch, and `n(...).s(sample)` for sample indexes. They are not interchangeable.
- Read the actual sound registry. Remote sample snippets from the website do not automatically work in the isolated editor. Import bytes through Sounds.
- Begin with one known oscillator and low gain when debugging silence, then add sample selection, timing and effects one step at a time.
- Check installed help before unfamiliar methods. Website examples may use a newer release.
- Long reverb, stacked voices, FM, resonance and distortion can raise peaks; audition conservatively and inspect clipping.
- Use seeded or deliberately bounded variation when a repeatable result matters. Randomness should support the phrase.
- Keep source readable and changes undoable. Snapshot a good version before experimentation.

Use strudel-test for a technical diagnosis and strudel-iterate for artistic refinement. The operation guide documents exact browser receipts and control arguments.

