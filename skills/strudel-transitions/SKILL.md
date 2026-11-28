---
name: strudel-transitions
description: "Connect Strudel sections with fills, subtraction, pickups, tails, and harmonic preparation."
license: GPL-3.0-only
tags: [strudel, music, strudel-studio]
triggers: ["transition","build","drop","fill","riser","section boundary"]
metadata:
  source: vanities/toaster-strudel
  source-revision: 1b53c590b1d84e9eff2904cdd29dae1e719c7014
  adaptation: Agent Zero Strudel Studio
---

# strudel-transitions

Read the [studio operation guide](../strudel-studio/references/operation-guide.md) before controlling the editor or audio. Use the `strudel_studio` tool; the live buffer and browser receipts are authoritative.

Read the outgoing and incoming sections together. Identify what changes at the boundary: rhythmic density, harmony, register, timbre or energy. Choose a transition that prepares that particular change.

Useful gestures include a short fill, a pickup note, one beat of subtraction, a held common tone, a filtered echo tail, a new texture arriving early, or a deliberate sudden cut. A riser is one option, not an obligatory layer. Give the incoming downbeat enough space to matter.

For a repeating phrase, use a documented conditional transformation such as every/whenmod to place a fill at the intended cycle. Verify its actual cycle phase. For a song, use arrange and explicit section patterns. Comments do not trigger the studio scheduler.

Check what happens to sustained notes, sample tails, delay and reverb. Replacing code does not imply a crossfade or instant cancellation of every tail. The studio's next-cycle scene operation runs on a browser update tick; it is useful for performance but not sample-accurate arrangement.

Keep a stable anchor through a gradual change, or make a hard cut intentional through rhythm/harmony. Match levels across the seam unless a level contrast is part of the brief. Listen around the boundary, not just to the middle of each section. Re-record after changing it; an earlier render cannot prove the final transition.

