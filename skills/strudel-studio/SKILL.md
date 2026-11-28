---
name: strudel-studio
description: "Operate Agent Zero’s Strudel editor and choose the right music skills."
license: AGPL-3.0-or-later
tags: [strudel, music, editor, audio]
triggers: [Strudel Studio, live coding music, Strudel editor, Strudel workshop]
---
# Strudel Studio

Use this skill to compose, edit, perform, debug or record in the user's shared Strudel Studio. Read [operation-guide.md](references/operation-guide.md) for exact tool arguments, concurrency and playback rules. Read [workshop.md](references/workshop.md) for a first-session teaching sequence based on the official workshop.

Select skills by the requested musical work; do not load the entire collection at once:

| Task | Skills |
| --- | --- |
| Koala sample exchange and native-app work | koala-sampler |
| New piece or complete song | strudel-compose, turn-the-crank |
| Perform or change running music | strudel-conduct, strudel-transitions |
| Rhythm, pulse, genre | strudel-groove, strudel-genres |
| Pitch, chords, hook, low end | strudel-harmony, strudel-melody, strudel-bass |
| Synthesis, effects, evolving parameters | strudel-sound-design, strudel-effects, strudel-automation |
| Sound selection and sample transformations | strudel-sample-library, strudel-sampling |
| Pattern combinators and experimentation | strudel-modifiers, strudel-weird, strudel-pro-tips |
| Full form and section boundaries | strudel-arrangement, strudel-transitions |
| Atmosphere and expressive brief | strudel-texture, strudel-emotion |
| Balance, refinement and troubleshooting | strudel-mixing, strudel-iterate, strudel-test |
| Supplied musical reference or artist lens | strudel-covers, style-bonobo |

Start with `strudel_studio read`. Inspect selected UTF-16 range, current revision, playing/evaluated state, loaded sounds and capabilities. The human may be typing while you work. Apply the smallest appropriate revision-checked change, preserve unrelated voices, and retry conflicts only after a fresh read and reconsideration.

Editing alone does not start audio unless Auto-play edits is on. Evaluation needs a real browser audio gesture and the user's playback request or Auto-play edits authorization. A receipt can show successful evaluation; it does not mean you heard the music. Help is available through `strudel_studio help` and the studio Help library. The [official function reference](https://strudel.cc/reference/) may describe newer functions than the pinned runtime.

The full collection's source mapping and adaptation boundaries are in [coverage.md](references/coverage.md). These skills use this plugin's tools and sound availability; upstream private player scripts, analysis vaults and personal preferences are excluded.

