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

## Develop

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest -q
```
