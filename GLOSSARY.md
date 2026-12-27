# Glossary

- **Word**: a run of letters, digits and apostrophes, lowercased. Anything else separates words.
- **Tally**: how many times each word appears in a text.
- **Text**: a file whose name ends in `.txt` or `.md`, anywhere under a folder, except inside a folder whose name starts with `.`. Its **name** is its path from the folder, with `/` between the parts.
- **Corpus**: all the texts of a folder.
- **Index**: what `wordtally-corpus` keeps about a corpus, in `.wordtally/` inside the folder.
- **Keyword weight**: how much a word sets a text apart: `(its count in the text / the words of the text) * (ln((1 + texts) / (1 + texts that have the word)) + 1)`, where `texts` is the number of texts in the corpus.
- **Overlap**: how alike two texts are: the number of distinct words they share, divided by the number of distinct words in either; 0 for two texts without a word.
