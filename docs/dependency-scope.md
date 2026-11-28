# Runtime dependency scope

The runtime uses the pinned Strudel editor/pattern packages and SuperDough synth,
sample and effects engine. Build metadata covers both the main bundle and the
separately compiled AudioWorklet. The source archive contains the corresponding
package sources and notices used by these builds.

## Excluded optional engine

Hydra and KabelSalat are outside the agreed plugin scope. MIDI hardware support
is deferred to a future update. The licensing evidence below documents why
KabelSalat code is not included in this distribution; it is not a promise to add it.

The npm `@kabelsalat/web@0.4.1` package declares AGPL-3.0-or-later, but its
`src/worklet.js` identifies adapted NoiseCraft code with a GPL-2.0 notice.
NoiseCraft's author requested preservation of the original license in the
[upstream discussion](https://github.com/maximecb/noisecraft/discussions/109).
That conversation does not establish a GPLv3 relicensing grant.

This distribution therefore does not include KabelSalat or its NoiseCraft-derived
engine. `frontend/kabel-unavailable.js` provides an original adapter that reports
the optional feature as unavailable. The ordinary SuperDough runtime is rebuilt
from its included source, with KabelSalat UGENs replaced by the empty original
`frontend/kabel-ugens-unavailable.js`. The unused upstream SuperDough `dist/`
directory is omitted from the source archive because it embeds that component.
The package lock retains upstream dependency resolution for reproducible install;
those names do not mean their code is shipped in the runtime or archive.

Standard oscillators, samples, effects, signals and recording remain available.
KabelSalat graph expressions deliberately return a feature error. No license grant
has been invented, no attribution removed from included source, and no upstream
package files in node_modules are modified by the build.

SuperDough's source notes GPLv3-derived WebDirt processors; their notices remain in
the source archive. GPLv3 text is included in licenses/toaster-strudel-GPL-3.0.txt.
The plugin's AGPLv3 license and included dependency notices remain applicable to
their respective components.

## Clock selection

The editor explicitly passes `sync: false` to the Strudel REPL, which selects its ordinary Cyclist scheduler. An upstream optional SharedWorker URL remains in bundled library code but is not selected by this studio. Cross-tab shared-clock synchronization is not provided.
