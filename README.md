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

Add `--ignore FILE` to leave out the words listed in FILE, one word per line. Words match whatever their case, and blank lines and lines starting with `#` list nothing. Ignored words are left out of everything the command reports: the total, the distinct count and the `--top` list. If FILE can't be read, or isn't valid UTF-8, the command prints `wordtally: can't read FILE: <reason>` to standard error and exits with code 1.

```bash
uv run wordtally --ignore ignore.txt --top 1 notes.txt
```

For a file holding `The cat sat. The cat ran!` and an ignore file holding `the` it prints:

```text
4 words, 3 distinct
2 cat
```

Add `--json` to print the tally as one JSON object instead of the text. Its keys are `words` and `distinct`, and `top` appears only with `--top`, as a list of `word` and `count` objects, most common first.

```bash
uv run wordtally --json --top 2 notes.txt
```

For a file holding `The cat sat. The cat ran!` it prints:

```text
{"words": 6, "distinct": 4, "top": [{"word": "cat", "count": 2}, {"word": "the", "count": 2}]}
```

Without `--top` it prints `{"words": 6, "distinct": 4}`.

## Develop

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest -q
```
