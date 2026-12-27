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

With `old.txt` holding `The cat sat on the sofa. The cat ran.` and `new.txt` holding `The dog sat on the sofa. A dog ran.`, it prints:

```text
old: 9 words, 6 distinct
new: 9 words, 7 distinct
shared: 5 distinct
only in old: 1 distinct
only in new: 2 distinct
overlap: 0.625
```

The overlap is the number of distinct words the two texts share, divided by the number of distinct words in either. It is `0.000` for two texts without a word. A text that can't be read, or isn't UTF-8, is named on standard error, and the exit code is 1.

Add `--show N` to list the words that differ after those six lines, at most N words under each heading. N must be at least 1.

```bash
uv run wordtally-compare --show 2 old.txt new.txt
```

For the two files above, these lines follow the six:

```text
only in old:
  2 cat
only in new:
  2 dog
  1 a
changed most:
  the 3 -> 2
```

`only in old` and `only in new` list words as `<count> <word>`, most common first. `changed most` lists the shared words whose count differs, as `<word> <old count> -> <new count>`, the largest difference first whichever way it went. Ties are alphabetical, and a list with nothing in it says `(none)`.

Add `--min-length N` to leave out words shorter than N characters, as with `wordtally`, or `--ignore FILE` to leave out every word listed in FILE. The words are left out of both texts and of everything the command reports, the figures and the lists. The two options can be given together, and N must be at least 1.

```bash
uv run wordtally-compare --min-length 4 old.txt new.txt
uv run wordtally-compare --ignore common.txt old.txt new.txt
```

FILE is UTF-8 text with one word per line, matched whatever its case. Blank lines and lines that start with `#` list nothing:

```text
# words too common to matter
the
a
```

Add `--rate` to compare by how often a word comes up, not how many times, which suits texts of different lengths. Wherever a word's count is shown, `--rate` shows its occurrences per 1,000 words of its text, to one decimal place. A text's words are those left after `--min-length` and `--ignore`.

```bash
uv run wordtally-compare --rate --show 2 old.txt new.txt
```

For the two files above, these lines follow the six, which stay as they are:

```text
only in old:
  222.2 cat
only in new:
  222.2 dog
  111.1 a
changed most:
  the 333.3 -> 222.2
```

With `--rate` the lists are ordered by rate. `changed most` lists the shared words whose rate differs, the largest difference in rate first. The choice and the order use the exact rates, so only the printed figures are rounded.

### Formats

`--format` takes `text`, `json` or `csv`. `text` is the default and prints what is shown above. `--min-length`, `--ignore` and `--rate` work with all three.

```bash
uv run wordtally-compare --format json old.txt new.txt
```

`json` prints one object on one line, with each `path` as you gave it:

```json
{"old": {"path": "old.txt", "words": 9, "distinct": 6}, "new": {"path": "new.txt", "words": 9, "distinct": 7}, "shared": 5, "only_in_old": 1, "only_in_new": 2, "overlap": 0.625}
```

With `--show 2` the object also has the three lists, a list with nothing in it being `[]`:

```json
"lists": {"only_in_old": [{"word": "cat", "count": 2}], "only_in_new": [{"word": "dog", "count": 2}, {"word": "a", "count": 1}], "changed_most": [{"word": "the", "old": 3, "new": 2}]}
```

```bash
uv run wordtally-compare --format csv old.txt new.txt
```

`csv` prints every word that is in either text, in alphabetical order, where `change` is the new count less the old one. `--show` makes no difference to it.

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

With `--rate`, the JSON lists and the three CSV columns hold rates to one decimal place. `change` is the difference of the exact rates, rounded where it is shown.

### In scripts

Add `--out FILE` to write the output, in whichever format you asked for, to FILE as UTF-8. Nothing is printed on standard output. If a text or the `--ignore` file can't be used, FILE is not written.

```bash
uv run wordtally-compare --format json --out result.json old.txt new.txt
```

Add `--fail-under X`, with X from 0 to 1, to make the exit code 3 when the overlap is below X. The output is the same either way. The overlap compared is the one shown, to three decimal places, so an overlap of `0.667` is not below 0.667.

```bash
uv run wordtally-compare --fail-under 0.7 old.txt new.txt
```

For the two files above, whose overlap is `0.625`, this exits with 3.

| Exit code | Meaning |
| --- | --- |
| 0 | The texts were compared, and the overlap is not below `--fail-under`, if given. |
| 1 | A file can't be read, isn't UTF-8 or, for `--out`, can't be written. It is named on standard error, and nothing is printed on standard output. |
| 2 | Usage error, such as `--fail-under 1.5`. |
| 3 | The overlap is below `--fail-under`. |

## Develop

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest -q
```
