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

```bash
uv run wordtally-compare old.txt new.txt
```

For `old.txt` holding `The cat sat on the sofa. The cat ran.` and `new.txt` holding `The dog sat on the sofa. A dog ran.` it prints:

```text
old: 9 words, 6 distinct
new: 9 words, 7 distinct
shared: 5 distinct
only in old: 1 distinct
only in new: 2 distinct
overlap: 0.625
```

The overlap is the number of distinct words the two texts share, divided by the number of distinct words in either. Two texts without a word have an overlap of `0.000`.

Add `--show N` to list the words that changed after those lines, at most N in each list. N must be at least 1.

```bash
uv run wordtally-compare --show 2 old.txt new.txt
```

For the same two files, the lines after the six are:

```text
only in old:
  2 cat
only in new:
  2 dog
  1 a
changed most:
  the 3 -> 2
```

`only in old` and `only in new` list the most common words first. `changed most` lists the shared words whose count differs, the largest difference first. Ties are listed alphabetically, and an empty list says `(none)`.

Add `--rate` to compare by how often a word comes up: the lists then show and are ordered by occurrences per 1,000 words of each text, and `changed most` holds the words whose rate differs. The six lines don't change.

```bash
uv run wordtally-compare --rate --show 1 old.txt new.txt
```

After the six lines it prints:

```text
only in old:
  222.2 cat
only in new:
  222.2 dog
changed most:
  the 333.3 -> 222.2
```

`--min-length N` leaves out words shorter than N characters, and `--ignore FILE` leaves out every word listed in FILE, one per line, whatever its case. Blank lines and lines that start with `#` list nothing. Both apply to both texts and to every figure and list.

```bash
uv run wordtally-compare --min-length 4 --ignore ignore.txt --show 5 old.txt new.txt
```

`--format json` prints one JSON object on one line in place of the text, for a script to read:

```bash
uv run wordtally-compare --format json old.txt new.txt
```

```json
{"old": {"path": "old.txt", "words": 9, "distinct": 6}, "new": {"path": "new.txt", "words": 9, "distinct": 7}, "shared": 5, "only_in_old": 1, "only_in_new": 2, "overlap": 0.625}
```

With `--show N` it also has `lists`, holding `only_in_old`, `only_in_new` and `changed_most`.

`--format csv` prints every word of either text in alphabetical order, with its count in each and the new count less the old one. `--show` makes no difference to it.

```bash
uv run wordtally-compare --format csv old.txt new.txt
```

```text
word,old,new,change
a,0,1,1
cat,2,0,-2
dog,0,2,2
on,1,1,0
ran,1,1,0
sat,1,1,0
sofa,1,1,0
the,3,2,-1
```

With `--rate`, the JSON lists and the three CSV columns hold rates to one decimal place. `--format text` is the default.

`--out FILE` writes the output, in whichever format, to FILE as UTF-8 and prints nothing. `--fail-under X`, with X from 0 to 1, makes the exit code 3 when the overlap is below X; the output is the same either way.

```bash
uv run wordtally-compare --format json --out result.json --fail-under 0.7 old.txt new.txt
```

The exit codes are:

- `0`: the texts were compared, and the overlap is not below `--fail-under`
- `1`: something went wrong, such as a file that can't be read or written
- `2`: a usage error
- `3`: the overlap is below `--fail-under`

## Develop

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest -q
```
