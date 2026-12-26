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

## A folder of texts

`wordtally-corpus` keeps an index of a folder of texts and answers from it. A text is a file whose name ends in `.txt` or `.md`, anywhere under the folder, except inside a folder whose name starts with `.`; links that lead out of the folder are not followed. The examples use a folder `notes` with two texts: `a.txt` holding `cat cat dog` and `b.txt` holding `dog bird`.

`index` builds the index, in `notes/.wordtally/`, which git ignores:

```bash
uv run wordtally-corpus index notes
```

prints `indexed 2 texts: 2 new, 0 changed, 0 removed, 0 unchanged`. Every run builds the index from nothing, so every text counts as new.

`list` prints each text's words and distinct words, then a line for the whole corpus, which counts a word once however many texts have it:

```bash
uv run wordtally-corpus list notes
```

```text
name   words  distinct
a.txt      3         2
b.txt      2         2
2 texts, 5 words, 3 distinct
```

Texts come in order of name. `--sort words` and `--sort distinct` put the largest first, and `--json` prints the same answer as one JSON object. `list` answers from the index as it is, so run `index` again after the texts change.

## Develop

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest -q
```
