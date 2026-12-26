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

Add `--show N` to list, after those lines, at most N of the words only the old text has, of those only the new one has, and of the shared words whose count changed most:

```bash
uv run wordtally-compare --show 2 old.txt new.txt
```

For the same two texts it adds:

```text
only in old:
  2 cat
only in new:
  2 dog
  1 a
changed most:
  the 3 -> 2
```

The first two lists have the most common words first, and `changed most` the largest change first, whether up or down. Words that tie are listed alphabetically, and a list with nothing in it says `(none)`. N must be at least 1.

Add `--rate` to compare texts of different lengths. The lists then show and order words by how often they come up per 1,000 words of their text, not by how many times. The six lines at the top stay as they are.

```bash
uv run wordtally-compare --rate --show 1 old.txt new.txt
```

adds:

```text
only in old:
  222.2 cat
only in new:
  222.2 dog
changed most:
  the 333.3 -> 222.2
```

Add `--format json` or `--format csv` to print the comparison for a script or a spreadsheet. `--format text` is what the command prints without the option.

JSON is one object on one line. It has a `lists` key only with `--show N`, and a list with nothing in it is `[]`:

```bash
uv run wordtally-compare --format json --show 1 old.txt new.txt
```

```json
{"old": {"path": "old.txt", "words": 9, "distinct": 6}, "new": {"path": "new.txt", "words": 9, "distinct": 7}, "shared": 5, "only_in_old": 1, "only_in_new": 2, "overlap": 0.625, "lists": {"only_in_old": [{"word": "cat", "count": 2}], "only_in_new": [{"word": "dog", "count": 2}], "changed_most": [{"word": "the", "old": 3, "new": 2}]}}
```

CSV has every word of either text in alphabetical order, whether or not you give `--show`. `change` is the new count less the old one:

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

With `--rate`, the JSON lists and the CSV columns hold rates. `change` is rounded from the exact difference, so it can be 0.1 off the difference of the two rounded rates beside it.

Two options leave words out of both texts and of everything the command reports, rates included. Add `--min-length N` to leave out words shorter than N characters, and `--ignore FILE` to leave out the words listed in a file:

```bash
uv run wordtally-compare --min-length 3 --ignore common.txt old.txt new.txt
```

The ignore list has one word per line, whatever its case. Blank lines and lines that start with `#` list nothing. A line that isn't a single word, such as `well-known`, leaves nothing out, because punctuation separates words:

```text
# articles
the
a
```

For the same two texts it prints:

```text
old: 5 words, 4 distinct
new: 5 words, 4 distinct
shared: 3 distinct
only in old: 1 distinct
only in new: 1 distinct
overlap: 0.600
```

Add `--out FILE` to write the output to a file, replacing what it held, and print nothing:

```bash
uv run wordtally-compare --format csv --out words.csv old.txt new.txt
```

Add `--fail-under X`, with X from 0 to 1, to stop a script when two texts have drifted too far apart. The output is the same, but the exit code is 3 when the overlap is below X. The overlap is compared as it is shown, to three decimal places:

```bash
uv run wordtally-compare --fail-under 0.7 old.txt new.txt
```

The exit codes are:

| Code | Meaning |
| --- | --- |
| 0 | The texts were compared. |
| 1 | A text or an ignore list can't be read or isn't valid UTF-8, or the `--out` file can't be written. Standard error names the file, and nothing is printed or written. |
| 2 | The command was called the wrong way, such as with `--show 0`. |
| 3 | The overlap is below `--fail-under`. |

## Develop

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest -q
```
