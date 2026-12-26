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

`index` builds the index, in `notes/.wordtally/`, which git ignores, or brings it up to date:

```bash
uv run wordtally-corpus index notes
```

prints `indexed 2 texts: 2 new, 0 changed, 0 removed, 0 unchanged`. A second `index` reads only the texts that are new or whose size or time of last change differs from the one in the index; a text whose content is still the same counts as unchanged, and a text that is gone is removed. A text that can't be read or isn't valid UTF-8 is left out and named on standard error, and the exit code is then 1.

`--min-length N` leaves out words shorter than N characters, N at least 1, and `--ignore FILE` leaves out the words listed in FILE, one per line, whatever their case. A listed word is split as the words of a text are, so `cat-flap` leaves out `cat` and `flap`. Both apply to everything the index answers:

```bash
uv run wordtally-corpus index --min-length 4 --ignore stopwords.list notes
```

The index remembers both, the ignore list as its words, so the file can go. A later `index` without an option keeps the one it has. When a given option differs from it, every text is read again and counts as changed.

`--full` throws the index away first and builds it with exactly the options given, so every text counts as new and an option not given leaves nothing out:

```bash
uv run wordtally-corpus index --full notes
```

It is also the way on from an index written by another version of the command.

`status` says whether `index` has anything to do, and changes nothing:

```bash
uv run wordtally-corpus status notes
```

prints `up to date: 2 texts`. After `a.txt` is edited and `c.txt` added, it prints this and exits with code 3:

```text
out of date: 1 new, 1 changed, 0 removed
changed a.txt
new c.txt
```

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
