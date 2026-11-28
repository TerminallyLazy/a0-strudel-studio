---
name: strudel-modifiers
description: "Transform Strudel patterns with time, structure, probability, and combinators."
license: GPL-3.0-only
tags: [strudel, music, strudel-studio]
triggers: ["modifiers","combinators","fast","slow","every","sometimes","mask","struct"]
metadata:
  source: vanities/toaster-strudel
  source-revision: 1b53c590b1d84e9eff2904cdd29dae1e719c7014
  adaptation: Agent Zero Strudel Studio
---

# strudel-modifiers

Read the [studio operation guide](../strudel-studio/references/operation-guide.md) before controlling the editor or audio. Use the `strudel_studio` tool; the live buffer and browser receipts are authoritative.

Choose a transformation by its musical job, then inspect its signature in installed help.

Time and order: `fast` compresses, `slow` expands, `early/late` shift, `rev` reverses order. `fastcat` fits alternatives into a cycle; `cat/slowcat` sequence across cycles. `stack` layers simultaneous patterns. `arrange` assigns explicit cycle spans.

Structure: `struct` imposes a rhythmic structure; `mask` gates an existing one. `euclid` distributes pulses, `ply` subdivides events, `segment` samples a continuous pattern into events. Preserve the distinction between changing event onsets and merely changing values.

Variation: `every`, `whenmod`, `sometimes` and `sometimesBy` apply transformations conditionally. `degradeBy` removes events probabilistically. `jux`, `off` and layered combinators create related copies; examine channel placement and gain. Arithmetic transformations such as `add` and `mul` operate on values and can interact with structured control objects.

```javascript
n("0 2 4 6").scale("C4:minor").s("triangle")
  .every(4, x => x.rev()).gain(.18)
```
Start with one modifier and query/evaluate its output before nesting several. Changing operation order can alter time alignment or structure even when a short audition sounds similar.

Bound event density, especially when multiplying fast, ply, echo and stacked patterns. Excessive event generation can overwhelm the scheduler. Use strudel-weird for intentional generative experiments and strudel-test to isolate a failing combination. Do not infer unavailable functions from familiar names in another live-coding language.

