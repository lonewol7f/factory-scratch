"""Finding the texts of a folder, and telling what changed."""

import hashlib
import os
import stat
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Literal

SUFFIXES = (".txt", ".md")

Kind = Literal["new", "changed", "unchanged", "removed"]


@dataclass(frozen=True)
class Fingerprint:
    """The size, time of last change and SHA-256 of a text, to tell whether it changed."""

    size: int
    mtime_ns: int
    sha256: str


@dataclass(frozen=True)
class Updated:
    """A text the index has to store: one it doesn't have, or one whose content differs."""

    name: str
    kind: Literal["new", "changed"]
    fingerprint: Fingerprint
    text: str


@dataclass(frozen=True)
class Unchanged:
    """A text whose content the index has."""

    name: str
    # Set when the text was read: its size and time are no longer those in the index.
    reread: Fingerprint | None = None
    kind: ClassVar[Literal["unchanged"]] = "unchanged"


@dataclass(frozen=True)
class Removed:
    """A text that leaves the index: it is gone, or `skipped` says why it can't be indexed."""

    name: str
    skipped: str | None = None
    kind: ClassVar[Literal["removed"]] = "removed"


@dataclass(frozen=True)
class Skipped:
    """A text that can't be indexed, or a folder that can't be listed, of which the index
    holds nothing, so nothing about it changes.
    """

    name: str
    skipped: str


Difference = Updated | Unchanged | Removed | Skipped


def find(folder: Path, onerror: Callable[[OSError], None]) -> Iterator[tuple[str, Path]]:
    """The name and path of every text under `folder`.

    `onerror` is told of each folder that can't be listed, whose texts are not found.
    """
    root = folder.resolve()
    for parent, folders, files in os.walk(folder, onerror=onerror):
        # Pruned in place, so the walk doesn't go in. It doesn't follow linked folders.
        folders[:] = [name for name in folders if not name.startswith(".")]
        for file in files:
            path = Path(parent, file)
            # A link counts only when it leads to a file that is in the folder.
            if file.endswith(SUFFIXES) and _is_file(path) and path.resolve().is_relative_to(root):
                yield path.relative_to(folder).as_posix(), path


def _is_file(path: Path) -> bool:
    """Whether `path` leads to a file, or may do but isn't allowed to be looked at."""
    try:
        return stat.S_ISREG(path.stat().st_mode)
    except PermissionError:
        # Still a text: reading it fails, so it is skipped by name instead of passed over.
        return True
    except OSError:
        return False


def compare(
    folder: Path, known: Mapping[str, Fingerprint], reread_all: bool = False
) -> Iterator[Difference]:
    """How each text under `folder`, and each one in `known`, stands against the index.

    A folder that can't be listed and holds no text in `known` is `Skipped` under its own name.

    With `reread_all`, every text is read, and one in `known` counts as changed.
    """
    seen = set()
    unlisted: list[OSError] = []
    for name, path in sorted(find(folder, unlisted.append)):
        seen.add(name)
        before = known.get(name)
        # A skipped text leaves the index if it was in it.
        skip = Removed if before else Skipped
        try:
            info = path.stat()
            now = (info.st_size, info.st_mtime_ns)
            if before and not reread_all and (before.size, before.mtime_ns) == now:
                yield Unchanged(name)
                continue
            content = path.read_bytes()
        except OSError as error:
            yield skip(name, skipped=error.strerror or str(error))
            continue
        found = Fingerprint(info.st_size, info.st_mtime_ns, hashlib.sha256(content).hexdigest())
        if before and not reread_all and before.sha256 == found.sha256:
            yield Unchanged(name, reread=found)
        else:
            try:
                text = content.decode("utf-8")
            except UnicodeDecodeError:
                yield skip(name, skipped="not UTF-8 text")
                continue
            yield Updated(name, "changed" if before else "new", found, text)
    # Every error `os.walk` reports names the folder, as a path that starts with `folder`.
    reasons = {Path(error.filename).relative_to(folder): error.strerror for error in unlisted}
    for name in known.keys() - seen:
        # A text in a folder that can't be listed may still be there: it can't be read.
        held_by = (why for part, why in reasons.items() if Path(name).is_relative_to(part))
        reason = next(held_by, None)
        yield Removed(name, skipped=reason)
    # A folder with a text in the index is heard of through that text, named above.
    for part, why in reasons.items():
        if not any(Path(name).is_relative_to(part) for name in known):
            yield Skipped(part.as_posix(), skipped=why or "can't be listed")
