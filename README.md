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

## Compare two texts

`wordtally-compare OLD NEW` compares the words of two texts, such as two drafts:

```bash
uv run wordtally-compare old.txt new.txt
```

For an `old.txt` holding `The cat sat on the sofa. The cat ran.` and a `new.txt` holding `The dog sat on the sofa. A dog ran.` it prints:

```text
old: 9 words, 6 distinct
new: 9 words, 7 distinct
shared: 5 distinct
only in old: 1 distinct
only in new: 2 distinct
overlap: 0.625
```

The overlap is the number of distinct words the two share, divided by the number of distinct words in either, to three decimal places. It is `0.000` for two texts without a word.

A text that can't be read, or that isn't valid UTF-8, is named on standard error, and the exit code is 1.

## Develop

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest -q
```
