# wordtally

A scratch project for trying out the software factory. It counts the words in text files.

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

### Several files

Give more than one path to get a line for each, in the order given, and then a total. The total's distinct count counts a word once, however many files have it.

```bash
uv run wordtally a.txt b.txt
```

With `a.txt` holding `The cat sat. The cat ran!` and `b.txt` holding `The dog ran.` it prints:

```text
a.txt: 6 words, 4 distinct
b.txt: 3 words, 3 distinct
total: 9 words, 5 distinct
```

`--top N` then lists the most common words of all the files together, after the total line, and `--min-length N` applies to every file. A file that can't be read is reported on standard error, the others are still counted, and the exit code is 1.

### Standard input

`-` stands for standard input, read as UTF-8, alone or beside files. It can be given only once; a file really named `-` can be given as `./-`.

```bash
echo 'The dog ran.' | uv run wordtally a.txt -
```

With `a.txt` as above it prints:

```text
a.txt: 6 words, 4 distinct
-: 3 words, 3 distinct
total: 9 words, 5 distinct
```

### JSON

`--json` prints one JSON object on one line in place of the text, in the same shape for one file and for several. `top` is there only with `--top`.

```bash
uv run wordtally --json --top 2 a.txt b.txt
```

With the same two files it prints:

```json
{"files": [{"path": "a.txt", "words": 6, "distinct": 4}, {"path": "b.txt", "words": 3, "distinct": 3}], "total": {"words": 9, "distinct": 5}, "top": [{"word": "the", "count": 3}, {"word": "cat", "count": 2}]}
```

## Develop

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest -q
```
