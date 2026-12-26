"""Reading a text from a file."""

from pathlib import Path


class ReadingError(Exception):
    """A file that can't be used. Its message names the file and says why."""


def read_text(path: Path) -> str:
    """The text in the UTF-8 file at `path`, without its byte order mark if it has one.

    Raises `ReadingError` when the file can't be read or isn't UTF-8.
    """
    try:
        return path.read_text(encoding="utf-8-sig")
    except OSError as err:
        raise ReadingError(f"can't read {path}: {err.strerror}") from err
    except UnicodeDecodeError as err:
        raise ReadingError(f"{path} is not UTF-8 text") from err
