"""The index of a folder: one SQLite file in `.wordtally/` inside it."""

import json
import os
import sqlite3
from collections import Counter
from collections.abc import Iterator
from contextlib import closing, contextmanager, suppress
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from wordtally.corpus import texts
from wordtally.tally import tally, words

FORMAT_VERSION = 2

# The index, the one a full build writes, and what SQLite may keep beside either.
_INDEX_FILES = tuple(
    f"{database}{suffix}"
    for database in ("index.db", "index.db.new")
    for suffix in ("", "-journal", "-wal", "-shm")
)


class OtherVersionError(Exception):
    """The index was written by another version of the command."""


class LinkError(Exception):
    """A path of the index is a link. Its argument is that path, from the folder of texts."""


def _unlinked(folder: Path, name: str) -> Path:
    """The path `name` of the index of `folder`. Raises LinkError when it is a link."""
    path = folder / name
    if path.is_symlink():
        raise LinkError(name)
    return path


def _home(folder: Path) -> Path:
    """The `.wordtally` of `folder`. Raises LinkError when it or a file of the index is a link."""
    home = _unlinked(folder, ".wordtally")
    for name in _INDEX_FILES:
        _unlinked(folder, f".wordtally/{name}")
    return home


@dataclass(frozen=True)
class Settings:
    """Which words the counts of an index leave out."""

    min_length: int = 1
    ignore: frozenset[str] = frozenset()

    def leaves_out(self, word: str) -> bool:
        return len(word) < self.min_length or word in self.ignore


@dataclass(frozen=True)
class Update:
    """What an update did: how many texts of each kind, and why each skipped one was."""

    counts: Counter[texts.Kind]
    skipped: dict[str, str]


def update(
    folder: Path,
    min_length: int | None = None,
    ignore: frozenset[str] | None = None,
    full: bool = False,
) -> Update:
    """Bring the index of `folder` up to date.

    A setting that is None stays as the index has it. With `full`, the index is thrown away
    first, so none is kept from it, and what state its file is in doesn't matter.
    """
    home = _home(folder)
    ignore_file = _unlinked(folder, ".wordtally/.gitignore")
    home.mkdir(exist_ok=True)
    _ignore_all(ignore_file)
    path = home / "index.db"
    if not full:
        return _write(path, folder, min_length, ignore)
    # Built beside the old index, which answers until the new one is whole.
    built = home / "index.db.new"
    built.unlink(missing_ok=True)
    try:
        done = _write(built, folder, min_length, ignore)
        _replace(path, built)
    finally:
        built.unlink(missing_ok=True)
    return done


def _ignore_all(path: Path) -> None:
    """Have the file at `path` ignore everything, without writing into one already there."""
    everything = b"*\n"
    with suppress(FileNotFoundError):
        if path.read_bytes() == everything:
            return
        path.unlink()
    # `x` makes a new file only, so a link put there since is not followed.
    with path.open("xb") as file:
        file.write(everything)


def _replace(path: Path, built: Path) -> None:
    """Put the index at `built` where the one at `path` is, with nothing of that one left."""
    # SQLite would play the journal of a cut-off run back into the new file. Reading the old
    # index rolls it back first, so that one is whole if this run dies before the move. A file
    # that is damaged can't be read, and has nothing to keep.
    with suppress(sqlite3.DatabaseError, OtherVersionError), _connected(path, "rw"):
        pass
    path.with_name(f"{path.name}-journal").unlink(missing_ok=True)
    os.replace(built, path)


def _write(
    path: Path, folder: Path, min_length: int | None, ignore: frozenset[str] | None
) -> Update:
    """Bring the index in the file at `path` up to date with the texts of `folder`."""
    counts: Counter[texts.Kind] = Counter()
    skipped: dict[str, str] = {}
    with _connected(path, "rwc") as (db, _):
        # One transaction: closing without the commit leaves the index as it was.
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            "CREATE TABLE IF NOT EXISTS texts (name TEXT PRIMARY KEY, size INTEGER,"
            " mtime_ns INTEGER, sha256 TEXT, lines TEXT, tally TEXT)"
        )
        db.execute("CREATE TABLE IF NOT EXISTS settings (min_length INTEGER, ignore TEXT)")
        had = _settings(db)
        settings = Settings(
            had.min_length if min_length is None else min_length,
            had.ignore if ignore is None else ignore,
        )
        db.execute("DELETE FROM settings")
        db.execute(
            "INSERT INTO settings VALUES (?, ?)",
            (settings.min_length, json.dumps(sorted(settings.ignore))),
        )
        for difference in texts.compare(folder, _known(db), reread_all=settings != had):
            _apply(db, difference, settings)
            if not isinstance(difference, texts.Skipped):
                counts[difference.kind] += 1
            if isinstance(difference, texts.Removed | texts.Skipped) and difference.skipped:
                skipped[difference.name] = difference.skipped
        db.execute(f"PRAGMA user_version = {FORMAT_VERSION}")
        db.execute("COMMIT")
    return Update(counts, skipped)


def _settings(db: sqlite3.Connection) -> Settings:
    row = db.execute("SELECT min_length, ignore FROM settings").fetchone()
    return Settings() if row is None else Settings(row[0], frozenset(json.loads(row[1])))


def _known(db: sqlite3.Connection) -> dict[str, texts.Fingerprint]:
    rows = db.execute("SELECT name, size, mtime_ns, sha256 FROM texts")
    return {name: texts.Fingerprint(size, mtime, sha256) for name, size, mtime, sha256 in rows}


def _apply(db: sqlite3.Connection, difference: texts.Difference, settings: Settings) -> None:
    """Write into the index what `difference` says about one text."""
    match difference:
        case texts.Removed(name=name):
            db.execute("DELETE FROM texts WHERE name = ?", (name,))
        case texts.Unchanged(name=name, reread=texts.Fingerprint() as found):
            # Read and found the same: keep the new time, so the next run doesn't read it.
            db.execute(
                "UPDATE texts SET size = ?, mtime_ns = ? WHERE name = ?",
                (found.size, found.mtime_ns, name),
            )
        case texts.Updated(name=name, fingerprint=found, text=text):
            lines = text.replace("\r\n", "\n").replace("\r", "\n").removesuffix("\n").split("\n")
            counts = Counter(
                {word: n for word, n in tally(text).items() if not settings.leaves_out(word)}
            )
            db.execute(
                "INSERT OR REPLACE INTO texts VALUES (?, ?, ?, ?, ?, ?)",
                (
                    name,
                    found.size,
                    found.mtime_ns,
                    found.sha256,
                    json.dumps(lines if text else []),
                    json.dumps(counts),
                ),
            )


@contextmanager
def _connected(path: Path, mode: Literal["rw", "rwc"]) -> Iterator[tuple[sqlite3.Connection, int]]:
    """The one place an index is opened: its connection, and the version that wrote it.

    Raises OtherVersionError for an index of another version.
    """
    uri = f"{path.resolve().as_uri()}?mode={mode}"
    with closing(sqlite3.connect(uri, uri=True, isolation_level=None)) as db:
        # The version is set in the transaction that writes the index, so 0 means never written.
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version not in (0, FORMAT_VERSION):
            raise OtherVersionError
        yield db, version


@contextmanager
def _opened(folder: Path) -> Iterator[sqlite3.Connection | None]:
    """The index of `folder`, open to be read, or None without an index."""
    path = _home(folder) / "index.db"
    if not path.is_file():
        yield None
        return
    # `rw` never creates the file, and can still roll back what a cut-off run left.
    with _connected(path, "rw") as (db, version):
        yield db if version else None


def ignored_words(path: str) -> frozenset[str]:
    """The words listed in the file at `path`, split as the words of a text are."""
    with open(path, encoding="utf-8") as file:
        return frozenset(words(file.read()))


def read(folder: Path) -> dict[str, Counter[str]] | None:
    """The tally of each text in the index of `folder`, by name, or None without an index."""
    with _opened(folder) as db:
        if db is None:
            return None
        rows = db.execute("SELECT name, tally FROM texts").fetchall()
    return {name: Counter(json.loads(counts)) for name, counts in rows}


def settings(folder: Path) -> Settings | None:
    """Which words the index of `folder` leaves out, or None without an index."""
    with _opened(folder) as db:
        return None if db is None else _settings(db)


def lines(folder: Path) -> dict[str, list[str]] | None:
    """The lines of each text in the index of `folder`, by name, or None without an index."""
    with _opened(folder) as db:
        if db is None:
            return None
        rows = db.execute("SELECT name, lines FROM texts").fetchall()
    return {name: json.loads(held) for name, held in rows}


def known(folder: Path) -> dict[str, texts.Fingerprint] | None:
    """What the index of `folder` holds to tell what changed, or None without an index."""
    with _opened(folder) as db:
        return None if db is None else _known(db)
