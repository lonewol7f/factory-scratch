"""The index of a folder: one SQLite file in `.wordtally/` inside it."""

import json
import sqlite3
from collections import Counter
from collections.abc import Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path

from wordtally.corpus import texts
from wordtally.tally import tally

FORMAT_VERSION = 1


@dataclass(frozen=True)
class Update:
    """What an update did: how many texts of each kind, and why each skipped one was."""

    counts: Counter[texts.Kind]
    skipped: dict[str, str]


def update(folder: Path) -> Update:
    """Bring the index of `folder` up to date."""
    home = folder / ".wordtally"
    home.mkdir(exist_ok=True)
    (home / ".gitignore").write_text("*\n", encoding="utf-8")
    counts: Counter[texts.Kind] = Counter()
    skipped: dict[str, str] = {}
    with closing(sqlite3.connect(home / "index.db", isolation_level=None)) as db:
        # One transaction: closing without the commit leaves the index as it was.
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            "CREATE TABLE IF NOT EXISTS texts (name TEXT PRIMARY KEY, size INTEGER,"
            " mtime_ns INTEGER, sha256 TEXT, lines TEXT, tally TEXT)"
        )
        for difference in texts.compare(folder, _known(db)):
            _apply(db, difference)
            if not isinstance(difference, texts.Skipped):
                counts[difference.kind] += 1
            if isinstance(difference, texts.Removed | texts.Skipped) and difference.skipped:
                skipped[difference.name] = difference.skipped
        db.execute(f"PRAGMA user_version = {FORMAT_VERSION}")
        db.execute("COMMIT")
    return Update(counts, skipped)


def _known(db: sqlite3.Connection) -> dict[str, texts.Fingerprint]:
    rows = db.execute("SELECT name, size, mtime_ns, sha256 FROM texts")
    return {name: texts.Fingerprint(size, mtime, sha256) for name, size, mtime, sha256 in rows}


def _apply(db: sqlite3.Connection, difference: texts.Difference) -> None:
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
            db.execute(
                "INSERT OR REPLACE INTO texts VALUES (?, ?, ?, ?, ?, ?)",
                (
                    name,
                    found.size,
                    found.mtime_ns,
                    found.sha256,
                    json.dumps(lines if text else []),
                    json.dumps(tally(text)),
                ),
            )


@contextmanager
def _opened(folder: Path) -> Iterator[sqlite3.Connection | None]:
    """The index of `folder`, open to be read, or None without an index."""
    path = folder / ".wordtally" / "index.db"
    if not path.is_file():
        yield None
        return
    # `mode=rw` never creates the file, and can still roll back what a cut-off run left.
    with closing(sqlite3.connect(f"{path.resolve().as_uri()}?mode=rw", uri=True)) as db:
        # The version is set in the transaction that writes the index, so 0 means never written.
        written = db.execute("PRAGMA user_version").fetchone()[0] != 0
        yield db if written else None


def read(folder: Path) -> dict[str, Counter[str]] | None:
    """The tally of each text in the index of `folder`, by name, or None without an index."""
    with _opened(folder) as db:
        if db is None:
            return None
        rows = db.execute("SELECT name, tally FROM texts").fetchall()
    return {name: Counter(json.loads(counts)) for name, counts in rows}


def known(folder: Path) -> dict[str, texts.Fingerprint] | None:
    """What the index of `folder` holds to tell what changed, or None without an index."""
    with _opened(folder) as db:
        return None if db is None else _known(db)
