# Commands

The ways to call `wordtally`, and what each prints.

| Command | Prints |
| --- | --- |
| `wordtally <file>` | `<n> words, <m> distinct` |
| `wordtally <file> <file>...` | `<file>: <n> words, <m> distinct` for each file, then `total: <n> words, <m> distinct` |
| `wordtally -` | The same as for a file, for the text on standard input; `-` can also stand beside files |
| `wordtally --json <file>...` | One JSON object on one line with `files`, `total` and, with `--top`, `top` |
