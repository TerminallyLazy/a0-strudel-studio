---
name: strudel-groove
description: "Shape Strudel rhythm, swing, accents, Euclidean patterns, and pocket."
license: GPL-3.0-only
tags: [strudel, music, strudel-studio]
triggers: ["groove","drums","rhythm","swing","syncopation","Euclidean","polymeter"]
metadata:
  source: vanities/toaster-strudel
  source-revision: 1b53c590b1d84e9eff2904cdd29dae1e719c7014
  adaptation: Agent Zero Strudel Studio
---

# strudel-groove

Read the [studio operation guide](../strudel-studio/references/operation-guide.md) before controlling the editor or audio. Use the `strudel_studio` tool; the live buffer and browser receipts are authoritative.

Read tempo and beats/cycle, then locate the rhythmic anchor: kick, backbeat, bass or a repeated melodic figure. Change fewer elements than you listen for. Groove is the relationship of accents and space, not just event density.

Build a simple kit with available sounds, then vary velocities and subdivisions:
```javascript
$kick: s("studio_bd*4").gain(.45)
$snare: s("~ studio_sd ~ studio_sd").gain(.3)
$hats: s("studio_hh*8").gain(".2 .08").swingBy(1/3,4)
```
In this installed API, `swingBy(amount, subdivisions)` delays the latter half of each subdivision; it is not a generic percentage knob. `late` and `early` shift in cycles. Choose offsets relative to the subdivision and tempo; do not interpret them as seconds.

Use syncopation to answer the anchor. Place quiet ghost notes around important accents, thin hats when another part is busy, and let bass placement complement the kick. Fills should signal phrase boundaries rather than interrupt every bar.

Euclidean notation `s("studio_hh(3,8)")` distributes pulses across slots. Combining (3,8) and (4,8) in the same cycle creates intersecting rhythms, not a 24-step polymeter. For polymeter or changing phrase lengths, deliberately choose distinct repeating lengths/rates and compute their alignment.

Use `struct`, `mask`, `euclid`, `ply`, `fast`, `slow`, `degradeBy` and conditional transformations after checking signatures. Preserve a stable anchor when introducing probability. Use strudel-genres for idiomatic starting points and strudel-bass for the low-end pocket.

