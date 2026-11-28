---
name: strudel-sampling
description: "Chop, slice, stretch, pitch, and sequence imported samples in Strudel Studio."
license: GPL-3.0-only
tags: [strudel, music, strudel-studio]
triggers: ["sampling","chop","slice","splice","loopAt","scrub","breakbeat","granular"]
metadata:
  source: vanities/toaster-strudel
  source-revision: 1b53c590b1d84e9eff2904cdd29dae1e719c7014
  adaptation: Agent Zero Strudel Studio
---

# strudel-sampling

Read the [studio operation guide](../strudel-studio/references/operation-guide.md) before controlling the editor or audio. Use the `strudel_studio` tool; the live buffer and browser receipts are authoritative.

Read the loaded sounds and asset metadata before writing a sample pattern. A sample name is usable only after its bytes are imported and decoded; links in arbitrary code are blocked by the isolated frame.

Choose the transformation:
- `begin/end` choose a normalized region.
- `speed` changes playback rate and pitch; negative rates reverse where supported.
- `loopAt(cycles)` fits by changing speed, so pitch can change. It is not pitch-preserving time stretch.
- `fit` fits to event duration.
- `chop(n)` divides into parts; ordering, repetition and filtering create granular textures.
- `slice(n, indices)` selects numbered slices, or use supported explicit boundary positions.
- `splice` also adjusts each slice's speed to its step duration.
- `striate` distributes progressive portions across repetitions.
- `scrub` patterns source positions; check installed examples and optional speed arguments.

For a loaded `my_break`, a small experiment is `s("my_break").slice(8,"0 1 2 3 4 5 [6 6] 7")`. This is conditional on that sample existing; do not insert it as a supposedly working default.

Retain a recognizable anchor while rearranging a break. Use short fades or envelopes to reduce clicks at arbitrary boundaries, and inspect whether tails overlap. Loop source tempo, current BPM and chosen cycle duration jointly determine playback speed. Keep an unprocessed snapshot for comparison.

For pitched samples, verify root pitch and indexing rather than assuming `note` preserves tuning. Audio decoding varies by browser/codec. Keep source and license metadata with imported assets and export the full project when portability is required.

