# Contributing to srt-doctor

Thanks for helping short-video creators ship readable subtitles.

## Reporting a problem

Open an issue with:

- the smallest `.srt` snippet that reproduces it (please remove anything private),
- the exact command you ran,
- what you expected, and what srt-doctor printed instead.

Broken real-world subtitle files are the most valuable reports — every
format edge case (odd timestamps, BOMs, CRLF, empty cues) makes the
checker better.

## Sending a change

1. Keep it zero-dependency: standard library only, one main file.
2. `fix` must never change subtitle text — timing and numbering only.
3. Add a unit test in `test_srt_doctor.py` for the case you fix.
4. Run `python3 -m unittest -v` before opening a pull request.

## Roadmap ideas

- ASS / WebVTT input support
- Per-platform presets (vertical-video line length and reading speed)
- Batch mode for a folder of caption files
