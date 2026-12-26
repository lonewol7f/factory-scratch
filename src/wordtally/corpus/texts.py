"""Finding the texts of a folder."""

import os
from collections.abc import Iterator
from pathlib import Path

SUFFIXES = (".txt", ".md")


def find(folder: Path) -> Iterator[tuple[str, Path]]:
    """The name and path of every text under `folder`."""
    root = folder.resolve()
    for parent, folders, files in os.walk(folder):
        # Pruned in place, so the walk doesn't go in. It doesn't follow linked folders.
        folders[:] = [name for name in folders if not name.startswith(".")]
        for file in files:
            path = Path(parent, file)
            # A link counts only when it leads to a file that is in the folder.
            if file.endswith(SUFFIXES) and path.is_file() and path.resolve().is_relative_to(root):
                yield path.relative_to(folder).as_posix(), path
