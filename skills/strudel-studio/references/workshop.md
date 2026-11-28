# Guided first session

Reference: [Strudel workshop](https://strudel.cc/workshop/getting-started/) and [function reference](https://strudel.cc/reference/). These original exercises use this plugin's bundled sounds so no external sample fetch is required.

Teach by changing one audible thing and explaining its role. Read the current piece first; preserve existing work in a snapshot or new piece. Let the user enable audio, then play only within their request.

1. **First sounds.** `s("studio_bd studio_sd studio_bd studio_sd")`. Four events share a cycle. Replace a step with `~` for a rest. Try `s("studio_bd*4, studio_hh*8")` to layer subdivisions.
2. **First notes.** `note("c4 eb4 g4 bb4").s("triangle").gain(.2)`. Compare explicit note names with `n("0 2 4 6").scale("C4:minor").s("triangle").gain(.2)`.
3. **First effects.** Add `.lpf(900)`, then a little `.room(.2)`. Compare the role of brightness versus ambience. Keep gain conservative.
4. **Pattern effects.** Try `.slow(2)`, `.rev()` and `.every(4,x=>x.rev())` individually. Show how time/order changes differ from pitch or timbre.
5. **Mini notation.** Compare spaces, `[nested subdivisions]`, `<cycle alternatives>`, commas, rests, repeat and slow. Add accents through a gain pattern. Do not overload the first exercise with all operators.
6. **Combine roles.** Label drums, bass and melody separately with `$drums:`, `$bass:` and `$lead:`. Demonstrate the mixer and the difference between a draft and the running revision.
7. **Make a phrase.** Write an answering motif, a small fill, and a contrasting section. Use arrange for a repeatable form and snapshots for live alternatives.
8. **Keep it.** Save; export .strudel for code or project JSON for samples too. Record only when requested and report the actual take's duration and clipping metadata.

The extended collection covers harmony, bass, synthesis, sample selection/chopping, modulation, effects, mix, expression, genre, complete form and iterative production. Choose the next skill based on the user's musical question.

