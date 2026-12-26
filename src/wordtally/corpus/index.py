"""The index of a folder: one SQLite file in `.wordtally/` inside it."""

import json
import os
import sqlite3
import stat
from collections import Counter
from collections.abc import Iterator
from contextlib import closing, contextmanager, suppress
from dataclasses import dataclass
from pathlib import Path

from wordtally.corpus import texts
from wordtally.tally import tally, words

FORMAT_VERSION = 2

# The index, the new one before it takes its place, and what SQLite may keep beside either.
_INDEX_FILES = tuple(
    f"{database}{suffix}"
    for database in ("index.db", "index.db.new")
    for suffix in ("", "-journal", "-wal", "-shm")
)


class OtherVersionError(Exception):
    """The index was written by another version of the command."""


class LinkError(Exception):
    """A path of the index is a link. Its argument is that path, from the folder of texts."""


def _unlinked(home: int, name: str) -> os.stat_result | None:
    """What is at `name` in the index folder open as `home`, or None for nothing.

    Raises LinkError when it is a link.
    """
    try:
        info = os.lstat(name, dir_fd=home)
    except FileNotFoundError:
        return None
    if stat.S_ISLNK(info.st_mode):
        raise LinkError(f".wordtally/{name}")
    return info


@contextmanager
def _home(folder: Path) -> Iterator[int]:
    """The `.wordtally` of `folder`, held open: what is in it is reached through this, so a link
    put in its place from now on is not followed.

    Raises LinkError when it or a file of the index is a link, and FileNotFoundError or
    NotADirectoryError when there is no folder there.
    """
    path = folder / ".wordtally"
    try:
        home = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError:
        # The error for a link differs between systems, and may be that for an ordinary file.
        if path.is_symlink():
            raise LinkError(".wordtally") from None
        raise
    try:
        for name in _INDEX_FILES:
            _unlinked(home, name)
        yield home
    finally:
        os.close(home)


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
    # What is there already, a link included, is for `_home` to judge.
    with suppress(FileExistsError):
        os.mkdir(folder / ".wordtally")
    with _home(folder) as home:
        _unlinked(home, ".gitignore")
        _ignore_all(home)
        old = None if full else _read(home, "index.db")
        content, mode = old or (b"", None)
        with _connected(content) as (db, _):
            done = _write(db, folder, min_length, ignore)
            _put(home, db.serialize(), mode)
    return done


@contextmanager
def _connected(content: bytes) -> Iterator[tuple[sqlite3.Connection, int]]:
    """The one place an index is opened: a database in memory holding what the index with the
    bytes `content` holds, and the version that wrote it. It holds nothing, and the version is 0,
    when those are no index. SQLite is given no path.

    Raises OtherVersionError for an index of another version.
    """
    with closing(sqlite3.connect(":memory:", isolation_level=None)) as db:
        # An empty file can't be deserialized, and holds nothing anyway.
        if content:
            # Bytes 18 and 19 say how the file is journaled. A database in memory can't be read
            # with a write-ahead log, which 2 stands for, so it is told there is none.
            if content[18:20] == b"\x02\x02":
                content = content[:18] + b"\x01\x01" + content[20:]
            db.deserialize(content)
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version not in (0, FORMAT_VERSION):
            raise OtherVersionError
        if version or not content:
            yield db, version
            return
    # No version: no index, such as another program's database. Nothing of it is taken over.
    with _connected(b"") as empty:
        yield empty


def _read(home: int, name: str) -> tuple[bytes, int] | None:
    """The bytes and the permissions of the file `name` in the index folder open as `home`, or None
    without one. Raises LinkError when it is a link.
    """
    try:
        # Without waiting: opening a pipe would last until somebody writes to it.
        opened = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=home)
    except FileNotFoundError:
        return None
    except OSError:
        # A link can't be opened this way, and neither can a socket, which is no file.
        found = _unlinked(home, name)
        if found is None or stat.S_ISREG(found.st_mode):
            raise
        return None
    try:
        info = os.fstat(opened)
        if not stat.S_ISREG(info.st_mode):
            return None
        with open(opened, "rb", closefd=False) as file:
            return file.read(), info.st_mode & 0o777
    finally:
        os.close(opened)


def _put(home: int, content: bytes, mode: int | None) -> None:
    """Put a new file holding `content` in the place of the index in the index folder open as
    `home`, with the permissions `mode`, or with those of any new file for None.
    """
    # Never written into: a new file takes its name, whatever that name led to.
    made = _create(home, "index.db.new", 0o644 if mode is None else mode)
    try:
        with open(made, "wb") as file:
            if mode is not None:
                # What the umask took from it at its making.
                os.fchmod(made, mode)
            file.write(content)
            file.flush()
            os.fsync(made)
        # A journal an earlier build left, of the old index or of one it was building.
        for journal in ("index.db-journal", "index.db.new-journal"):
            _delete(home, journal)
        os.replace("index.db.new", "index.db", src_dir_fd=home, dst_dir_fd=home)
    except BaseException:
        with suppress(FileNotFoundError):
            os.unlink("index.db.new", dir_fd=home)
        raise


def _delete(home: int, name: str) -> None:
    """Delete `name` from the index folder open as `home`, when it is there.

    Raises LinkError when it is a link.
    """
    if _unlinked(home, name):
        with suppress(FileNotFoundError):
            os.unlink(name, dir_fd=home)


def _create(home: int, name: str, mode: int) -> int:
    """Make `name` in the index folder open as `home` as a new file, open to be written. An
    ordinary file there is deleted first, never written into.

    Raises LinkError when a link is there, which making a new file never follows.
    """
    _delete(home, name)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    try:
        return os.open(name, flags, mode, dir_fd=home)
    except FileExistsError:
        _unlinked(home, name)
        raise


def _ignore_all(home: int) -> None:
    """Have the .gitignore in the index folder open as `home` ignore everything, without writing
    into one already there.
    """
    name, everything = ".gitignore", b"*\n"
    held = _read(home, name)
    if held and held[0] == everything:
        return
    with open(_create(home, name, 0o666), "wb") as file:
        file.write(everything)


def _write(
    db: sqlite3.Connection, folder: Path, min_length: int | None, ignore: frozenset[str] | None
) -> Update:
    """Bring the index in `db` up to date with the texts of `folder`."""
    counts: Counter[texts.Kind] = Counter()
    skipped: dict[str, str] = {}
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
def _opened(folder: Path) -> Iterator[sqlite3.Connection | None]:
    """A copy of the index of `folder` to read, or None without an index."""
    content = b""
    # Without the folder, or with a file in its place, there is no index.
    with suppress(FileNotFoundError, NotADirectoryError), _home(folder) as home:
        content, _ = _read(home, "index.db") or (b"", None)
    with _connected(content) as (db, version):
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
