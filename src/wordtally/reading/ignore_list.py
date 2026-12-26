"""Reading an ignore list, the words to leave out of a tally."""

from pathlib import Path

from wordtally.reading.text import read_text


def read_ignore_list(path: Path) -> set[str]:
    """The words listed in the file at `path`, one per line, lowercased as a tally has them.

    Blank lines and lines that start with `#` list nothing. A line that isn't one word, such as
    `well-known`, matches no word of a tally. Raises `ReadingError` when the file can't be read
    or isn't UTF-8.
    """
    lines = (line.strip() for line in read_text(path).splitlines())
    return {line.lower() for line in lines if line and not line.startswith("#")}
