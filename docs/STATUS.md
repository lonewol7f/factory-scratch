# Status

What each command of this package prints.

| Module | Prints |
| --- | --- |
| `cli` | Words and distinct words, with `--top` and `--min-length` |
| `sentences` | Sentences and the average words per sentence, as `<n> sentences, <a> words on average` |
| `letters` | The five most common letters a to z, case ignored, one per line as `<letter> <count>`, most common first and ties in alphabetical order |
| `lines` | Lines and blank lines, as `<n> lines, <m> blank` |
| `longest` | The longest word and its length, as `<word> <length>`; the first wins a tie; nothing for a file without words |
