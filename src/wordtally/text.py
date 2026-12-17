"""Reading text files."""

from pathlib import Path


class TextError(Exception):
    """A text file that can't be read as UTF-8 text."""


def read_text(path: Path) -> str:
    """Read a UTF-8 file, dropping a byte-order mark at its start."""
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        raise TextError(f"{path} is not UTF-8 text") from None
    except OSError as err:
        raise TextError(f"can't read {path}: {err.strerror}") from None
