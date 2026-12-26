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

`index` builds the index, in `notes/.wordtally/`, which git ignores, or brings it up to date. A link in the place of that folder, of the `.gitignore` in it or of a file of the index is refused and not followed, wherever it leads; `notes` itself may be a link. A link put in the place of the index folder or of a file in it while a command runs is not followed either. No command removes such a link, so delete it by hand.

`index` puts a new file in the place of the old index and never writes into one that is there, so a file that `index.db` is a hard link to keeps its content.

```bash
uv run wordtally-corpus index notes
```

prints `indexed 2 texts: 2 new, 0 changed, 0 removed, 0 unchanged`. A second `index` reads only the texts that are new or whose size or time of last change differs from the one in the index; a text whose content is still the same counts as unchanged, and a text that is gone is removed. A text that can't be read or isn't valid UTF-8 is left out and named on standard error, and the exit code is then 1. So is a folder that can't be opened; when the index has texts in it, those are named instead.

`--min-length N` leaves out words shorter than N characters, N at least 1, and `--ignore FILE` leaves out the words listed in FILE, one per line, whatever their case. A listed word is split as the words of a text are, so `cat-flap` leaves out `cat` and `flap`. Both apply to everything the index answers:

```bash
uv run wordtally-corpus index --min-length 4 --ignore stopwords.list notes
```

The index remembers both, the ignore list as its words, so the file can go. A later `index` without an option keeps the one it has. When a given option differs from it, every text is read again and counts as changed.

`--full` throws the index away first and builds it with exactly the options given, so every text counts as new and an option not given leaves nothing out:

```bash
uv run wordtally-corpus index --full notes
```

It is also the way on from an index written by another version of the command, and from a damaged one, so there is never a need to delete `.wordtally` by hand. A link in it is the exception: `--full` doesn't replace one.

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

`search` lists the texts that have every word given, with the count of each:

```bash
uv run wordtally-corpus search notes dog
```

```text
a.txt: 1 dog
b.txt: 1 dog
```

The text with the most occurrences of all the words together comes first, ties in order of name. Words are matched whatever their case, and each has to be one word as `wordtally` splits words. When no text is found it prints `no text found` and exits with code 1. A word the index leaves out, because it is ignored or too short, is an error. Like `list`, `search` answers from the index and never reads the texts.

`--any` lists the texts that have at least one of the words:

```bash
uv run wordtally-corpus search --any notes cat bird
```

```text
a.txt: 2 cat, 0 bird
b.txt: 0 cat, 1 bird
```

`--context N` adds, under each text, up to N of its lines that have one of the words, with their line numbers, as they were when the text was indexed. N must be at least 1.

```bash
uv run wordtally-corpus search --context 1 notes dog
```

```text
a.txt: 1 dog
  1: cat cat dog
b.txt: 1 dog
  1: dog bird
```

`--json` prints the answer as one JSON object, with `lines` for each text when `--context` is given:

```bash
uv run wordtally-corpus search --json notes dog
```

```text
{"words": ["dog"], "texts": [{"name": "a.txt", "counts": {"dog": 1}}, {"name": "b.txt", "counts": {"dog": 1}}]}
```

`keywords` prints, for each text, the words that set it apart from the rest of the corpus:

```bash
uv run wordtally-corpus keywords --weights notes
```

```text
a.txt: cat (0.9370), dog (0.3333)
b.txt: bird (0.7027), dog (0.5000)
```

A word's weight in a text is `(its count in the text / the words of the text) * (ln((1 + texts) / (1 + texts that have the word)) + 1)`, where `texts` is the number of texts in the corpus. The highest weight comes first, ties in alphabetical order. A name after the folder, as in `keywords notes a.txt`, answers for that text only. `--top K` says how many words, K at least 1; without it, 5. Without `--weights` the words are shown alone, and a text without a word shows `(no words)`. `--json` prints the answer as one JSON object, always with the weights.

`alike` lists the other texts by their overlap with the one named: the distinct words the two share, divided by the distinct words in either.

```bash
uv run wordtally-corpus alike notes a.txt
```

```text
0.333 b.txt
```

The most alike come first, ties in order of name. `--top N` says how many texts, N at least 1; without it, 5. With no other text it prints `no other text`. `--json` prints the answer as one JSON object.

`keywords` and `alike` find the text named also when its accented letters are stored in another form than you type them, as one character or as a letter and a separate accent (canonical equivalence in Unicode). A text with exactly the name typed comes first; without one, the first in order of name of the equivalent ones. The answer shows the name as the index has it.

`report` prints a report of the whole corpus in Markdown:

```bash
uv run wordtally-corpus report notes
```

````text
# Corpus report: notes

2 texts, 5 words, 3 distinct

## Texts

| name | words | distinct | keywords |
| --- | --- | --- | --- |
| a.txt | 3 | 2 | cat, dog |
| b.txt | 2 | 2 | bird, dog |

## Most common words

| word | count | texts |
| --- | --- | --- |
| dog | 2 | 2 |
| cat | 2 | 1 |
| bird | 1 | 1 |

## Most alike

| first | second | overlap |
| --- | --- | --- |
| a.txt | b.txt | 0.333 |
````

`Texts` has every text in order of name, with its five keywords. `Most common words` has the ten most common words of the corpus and how many texts have each; among words with the same count, the one in more texts comes first, then alphabetical order. `Most alike` has the five pairs of texts with the highest overlap, ties in order of name; with fewer than two texts it says `Fewer than two texts.` instead. The same index always gives the same report, byte for byte. The heading `Corpus report: <name>` has the folder's own name, however the folder is typed: in the case and the form of accents it is stored in, and through a link the name of the folder the link leads to. When the folder above can't be listed, the stored name can't be looked up, and the heading has the name the folder was given by, once links are followed.

`--out FILE` writes the report to FILE as UTF-8 and prints nothing:

```bash
uv run wordtally-corpus report --out report.md notes
```

`--format html` writes the same report as one HTML page that stands alone, with no script and nothing loaded from elsewhere:

```bash
uv run wordtally-corpus report --format html --out report.html notes
```

## Develop

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest -q
```
