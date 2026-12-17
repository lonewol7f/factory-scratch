# wordtally

A scratch project for trying out the software factory. It counts the words in a text file.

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

Add `--stopwords LIST` to leave out the words in the file `LIST`, which holds one word on each line. Its words are lowercased, and blank lines and lines starting with `#` are ignored. Like `--min-length`, it leaves the words out of everything the command reports. A list that can't be read gives the same message and exit code 1 as a text file that can't be read.

```bash
uv run wordtally --stopwords stop.txt notes.txt
```

For a list holding `the` and a file holding `The cat sat. The cat ran!` it prints `4 words, 3 distinct`.

Add `--json` to print one JSON object instead of lines: `{"words": <n>, "distinct": <n>}`, with `"top": [[<word>, <count>], ...]` added when `--top` is given. `--min-length` and `--stopwords` apply as they do without `--json`.

```bash
uv run wordtally --json --top 1 notes.txt
```

For a file holding `The cat sat. The cat ran!` it prints:

```text
{"words": 6, "distinct": 4, "top": [["cat", 2]]}
```

## Develop

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest -q
```
