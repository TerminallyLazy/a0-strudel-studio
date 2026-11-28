---
name: strudel-sample-library
description: "Choose available Strudel instruments and import sample banks with source metadata."
license: GPL-3.0-only
tags: [strudel, music, strudel-studio]
triggers: ["samples","sample library","soundfont","General MIDI","instrument","bank","missing sound"]
metadata:
  source: vanities/toaster-strudel
  source-revision: 1b53c590b1d84e9eff2904cdd29dae1e719c7014
  adaptation: Agent Zero Strudel Studio
---

# strudel-sample-library

Read the [studio operation guide](../strudel-studio/references/operation-guide.md) before controlling the editor or audio. Use the `strudel_studio` tool; the live buffer and browser receipts are authoritative.

The registry returned by `strudel_studio sounds` is the truth for this session. This plugin initially supplies synthesized studio_bd, studio_sd and studio_hh plus the registered synth/ZZFX sounds. It does not silently preload the upstream Toaster player's VCSL, Dirt, drum-machine or 128 General MIDI libraries.

Choose by role: short kick and snare transients, closed/open percussion, pitched mallets, plucked or sustained strings, winds, brass, choir, organs, keys, texture or bass. First reuse a suitable loaded sound. If a specific acoustic color is essential, import a permitted recording or bank and retain its provenance. A synth approximation can be offered as such, not mislabeled as a sampled instrument.

The Sounds panel and import_samples tool import WAV/MP3/Ogg/FLAC, up to 12 MB per file and 32 MB per piece, with up to 64 assets. HTTPS JSON bank import runs in the parent browser without credentials; the host must allow CORS. Redirects, literal IP addresses, localhost, single-label names and .local/.localhost names are rejected. Accepted DNS hostnames are not checked for private-network resolution. Importing a large upstream bank may exceed these bounds: choose a relevant subset.

Multi-file manifests currently expose separate names such as bank_0 and bank_1; use the returned names rather than assuming `bank:1` or `.bank("...")` was registered. Remote `samples("github:...")`, shabda, soundfont downloads and external scripts cannot fetch from the isolated editor. Those require explicit parent-side import support; do not promise automatic availability.

Audition a known loaded sound at low level. For silence, check audio unlock, asset name, event timing, gain, filtering and decode errors before adding dependencies. Export project JSON to carry sample bytes and source/license metadata. Plain .strudel export contains code only. See strudel-sampling for transformations.


Agent workflow: import_samples with an HTTPS manifest url, or files:[{path,name,source,license}] for audio explicitly selected by the user and accessible to the framework. The tool loads it into the active piece and returns a browser receipt; inspect sounds before writing its name. Use open/create, workspace panel:sounds, audition, then apply_patch. Do not scan unrelated files.
