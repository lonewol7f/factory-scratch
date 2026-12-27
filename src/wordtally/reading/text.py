"""Reading a text file."""

from pathlib import Path


class ReadError(Exception):
    """A file couldn't be read as text. The message names it and says why."""


def read_text(path: Path) -> str:
    """The text of the UTF-8 file at `path`."""
    try:
        return path.read_text(encoding="utf-8")
    except OSError as err:
        raise ReadError(f"can't read {path}: {err.strerror}") from err
    except UnicodeDecodeError as err:
        raise ReadError(f"{path} is not UTF-8 text") from err
