"""Reading the files a command is given."""

from pathlib import Path


class ReadError(Exception):
    """A file can't be used. The message names it and says why."""


def read_text(path: Path) -> str:
    """The text of the UTF-8 file at `path`, or `ReadError`."""
    try:
        return path.read_text(encoding="utf-8")
    except OSError as err:
        raise ReadError(f"can't read {path}: {err.strerror}") from err
    except UnicodeDecodeError as err:
        raise ReadError(f"{path} is not UTF-8 text") from err


def read_ignore_list(path: Path) -> frozenset[str]:
    """The words listed in the file at `path`, one per line, lowercased as words are.

    Blank lines and lines that start with `#` list nothing.
    """
    lines = read_text(path).removeprefix("\ufeff").splitlines()
    listed = (line.strip().lower() for line in lines if not line.startswith("#"))
    return frozenset(word for word in listed if word)
