# Status

What each command of this package prints.

| Module | Prints |
| --- | --- |
| `cli` | Words and distinct words, with `--top` and `--min-length` |
| `lines` | `<n> lines, <m> blank` for a file; run as `python -m wordtally.lines <file>` |
| `sentences` | `<n> sentences, <a> words on average` (average to one decimal) |
| `longest` | The longest word of a file and its length, as `<word> <length>`; the first wins a tie, nothing for a file without words. |
| `letters` | The five most common letters a to z, case ignored, as `<letter> <count>`, one per line |
