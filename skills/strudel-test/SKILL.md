---
name: strudel-test
description: "Diagnose Strudel code, silence, timing, editor conflicts, and recording evidence."
license: GPL-3.0-only
tags: [strudel, music, strudel-studio]
triggers: ["test Strudel","debug","silent","parse error","verify music","render"]
metadata:
  source: vanities/toaster-strudel
  source-revision: 1b53c590b1d84e9eff2904cdd29dae1e719c7014
  adaptation: Agent Zero Strudel Studio
---

# strudel-test

Read the [studio operation guide](../strudel-studio/references/operation-guide.md) before controlling the editor or audio. Use the `strudel_studio` tool; the live buffer and browser receipts are authoritative.

Use a focused ladder and stop when the failure is explained.

1. Read the live buffer, revision, error, unlocked/playing state and capabilities. Check that the active chat and piece are correct. A saved file can differ from the unsaved editor.
2. For an error, inspect the indicated source and installed function help. Reduce a problematic voice in a snapshot or separate test piece; preserve the original.
3. For silence, require a real Enable audio gesture, then a loaded oscillator or bundled sample at conservative gain. Check muted/solo voices, master level, rests, filters, sample names and browser decode errors.
4. For timing, calculate cps/BPM with beats/cycle and inspect event placement. Distinguish event values from event structure and seconds from cycles.
5. For playback, inspect the browser acknowledgement and evaluatedRevision. An applied patch is not an evaluated pattern. A timeout is an uncertain result; read before retrying.
6. For a requested recording, use the studio WAV control, wait for completion metadata, and inspect actual duration, sample rate, peak and clipped samples. A cycle count is converted to frames using tempo at recording start; later tempo changes do not retime it.
7. After the last edit, repeat only the check affected by that edit and save the verified revision.

Do not use upstream-only Makefiles, React-player endpoints, headless render scripts or audio-analysis tools unless they actually exist and are authorized in this environment. Do not pretend to hear through telemetry. Report a parse/evaluation check separately from an audible audition and musical judgment.

For a hung frame, use Panic to preserve the draft and recreate the runtime. CPU-bound JavaScript can block a browser main thread; the isolation boundary does not guarantee recovery from every infinite loop.

