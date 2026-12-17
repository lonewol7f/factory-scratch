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

Add `--sentences` to also print `<n> sentences`, and `--paragraphs` to also print `<n> paragraphs`. Each line comes after the words summary and any `--top` list, and with both flags the sentences line comes first. A sentence ends at `.`, `!` or `?` followed by whitespace or the end of the text, and words after the last such mark count as one more sentence. Abbreviations such as "Dr." are not handled, so each counts as a sentence end. Paragraphs are separated by one or more blank lines. Both counts cover the whole text, so `--min-length` does not change them.

```bash
uv run wordtally --sentences --paragraphs notes.txt
```

For a file holding `One. Two!` and `Three?` in two paragraphs it prints:

```text
3 words, 3 distinct
3 sentences
2 paragraphs
```

## Develop

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest -q
```
