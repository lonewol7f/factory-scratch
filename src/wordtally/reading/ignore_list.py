"""Reading an ignore list: a file of words to leave out."""

from pathlib import Path

from wordtally.reading.text import read_text


def read_ignore_list(path: Path) -> frozenset[str]:
    """The words the UTF-8 file at `path` lists, one per line, lowercased.

    Blank lines and lines that start with `#` list nothing.
    """
    lines = read_text(path).splitlines()
    return frozenset(
        line.strip().lower() for line in lines if line.strip() and not line.startswith("#")
    )
