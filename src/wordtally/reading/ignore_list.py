"""Reading an ignore list: a file of words to leave out."""

from pathlib import Path

from wordtally.reading.text import read_text
from wordtally.tally import words


def read_ignore_list(path: Path) -> frozenset[str]:
    """The words the UTF-8 file at `path` lists, one per line, split as a text's words are.

    Blank lines and lines that start with `#`, with or without spaces before it, list nothing.
    A byte order mark at the start of the file is not part of its first line.
    """
    lines = read_text(path).removeprefix("\ufeff").splitlines()
    return frozenset(
        word for line in lines if not line.lstrip().startswith("#") for word in words(line)
    )
