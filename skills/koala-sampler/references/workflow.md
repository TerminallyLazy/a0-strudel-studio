# Koala creation workflow

Original operating guidance based on the user-supplied Koala manual and the official [desktop](https://manual.koalasampler.com/tablet/13-desktop/), [main menu](https://manual.koalasampler.com/mobile/7-main-menu/) and [settings](https://manual.koalasampler.com/mobile/8-settings/) chapters. Installed features and remapped shortcuts take precedence over these defaults.

## Samples and sound design

Observe the selected pad, bank and source first. Import into an empty pad. Trim the intended region, audition only when requested, then shape pitch, envelope, level and pan. Choose one-shot versus held/gated behavior deliberately. Reverse, normalization and destructive waveform edits have different musical consequences; retain a source copy for substantial transformations. For chopping, inspect slice boundaries/transients and pad allocation before committing slices. Use time stretching when duration should change independently of pitch; use ordinary resampling when pitch-duration coupling is desired.

Koala can sample its own output and resample a loop. Confirm the input mode and target pad before recording to avoid capturing the wrong source. Do not silently change audio devices or arm a microphone. Stem splitting and plugin/synth features depend on the installed build and resources; inspect availability and do not install or download extras without authorization.

## Sequences and arrangement

Check tempo, sequence length, quantization, swing and active sequence before adding notes. Start with a short groove, then duplicate to a new slot for variation. Use the piano roll for pitch, timing and velocity when the task needs precision. Keep the existing pattern intact unless asked to edit it. Verify the current recording state before playing pads: a musical audition while Record is armed can alter the sequence.

Sequences, sample banks and keyboard mode are distinct. Default desktop mappings use the 4-by-4 QWERTY group for pads, brackets for sample banks, Tab for screen changes and Space for transport. Keyboard mode changes those meanings. Read the app's QWERTY map when an action is ambiguous; never infer a pad from a remembered coordinate after the window has resized.

## Performance and mixing

Inspect bus assignment and level before effects. Use modest gain and leave headroom when layering samples or resampling effects. Koala performance effects are immediate controls; mixer effects and per-pad edits can persist differently. Reset a performance gesture only when requested or when it is part of the intended audition. Save a separate song version before major routing or sequence changes.

Native MIDI controllers, MIDI-out pads and Link are Koala features. They require their own device/settings verification and are separate from this plugin's file exchange. Do not alter clock mode or MIDI mappings merely to transfer a WAV.

## Export choices

For Strudel interoperability, choose PCM WAV, normally 44.1 or 48 kHz and 16 or 24 bits as appropriate. RAW sample export preserves source material; EDITED renders pad processing. A sequence MIX exports one stereo file; STEMS separates pad contributions; BUSES follows the mixer where supported. Verify which effects are rendered by inspecting the export options and listening when available. Name files by musical purpose, preserve the original, and select one file at a time for import into Strudel.

The companion transfer never edits Koala's private settings or song format. `.koala` exports are useful backups and portable songs for Koala itself; audio exports are the bridge to Strudel. Treat a completed transfer hash, a loaded waveform, playback, and actual listening as separate evidence.
