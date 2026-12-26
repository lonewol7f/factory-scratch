# wordtally

A scratch project for trying out the software factory. It counts the words in one or more text files.

```bash
uv sync
uv run wordtally notes.txt
```

prints `120 words, 64 distinct`. Words are lowercased, and punctuation separates them.

Add `--top N` to list the N most common words after that line, one per line as `<count> <word>`. Words with the same count are listed alphabetically, and N must be at least 1.

```bash
uv run wordtally --top 2 notes.txt
```

For a file holding `The cat sat. The cat ran!` it prints:

```text
6 words, 4 distinct
2 cat
2 the
```

Add `--min-length N` to leave out words shorter than N characters. They are left out of everything the command reports: the total, the distinct count and the `--top` list. N must be at least 1.

```bash
uv run wordtally --min-length 4 --top 1 notes.txt
```

For a file holding `The cat sat on the sofa. The cat ran home!` it prints:

```text
2 words, 2 distinct
1 home
```

Give several paths to count them all at once. Each has its own line, in the order given, and a total follows. The total's distinct count counts a word once, however many files have it.

```bash
uv run wordtally a.txt b.txt
```

For `a.txt` holding `The cat sat. The cat ran!` and `b.txt` holding `The dog ran.` it prints:

```text
a.txt: 6 words, 4 distinct
b.txt: 3 words, 3 distinct
total: 9 words, 5 distinct
```

With several paths, `--top N` lists the most common words of all of them together, after the total, and `--min-length N` applies to every path.

A path that can't be read is reported on standard error. The others are still counted, and the exit code is 1.

Give `-` as a path to read standard input, alone or beside files. It can be given once.

```bash
echo "The dog ran." | uv run wordtally a.txt -
```

prints:

```text
a.txt: 6 words, 4 distinct
-: 3 words, 3 distinct
total: 9 words, 5 distinct
```

To count a file that is itself named `-`, give it as `./-`.

Add `--json` to print one JSON object on one line in place of the text. Its shape is the same for one path and for several, and `top` is there only with `--top`.

```bash
uv run wordtally --json --top 2 a.txt b.txt
```

prints:

```json
{"files": [{"path": "a.txt", "words": 6, "distinct": 4}, {"path": "b.txt", "words": 3, "distinct": 3}], "total": {"words": 9, "distinct": 5}, "top": [{"word": "the", "count": 3}, {"word": "cat", "count": 2}]}
```

A path that can't be read is left out of `files` and reported on standard error, and the exit code is 1.

## Develop

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest -q
```
