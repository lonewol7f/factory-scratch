"""The index of a folder: one SQLite file in `.wordtally/` inside it."""

import hashlib
import json
import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path

from wordtally.corpus import texts
from wordtally.tally import tally

FORMAT_VERSION = 1


def build(folder: Path) -> int:
    """Index the texts of `folder` from nothing, and say how many there are."""
    home = folder / ".wordtally"
    home.mkdir(exist_ok=True)
    (home / ".gitignore").write_text("*\n", encoding="utf-8")
    with closing(sqlite3.connect(home / "index.db", isolation_level=None)) as db:
        # One transaction: closing without the commit leaves the index as it was.
        db.execute("BEGIN IMMEDIATE")
        db.execute("DROP TABLE IF EXISTS texts")
        db.execute(
            "CREATE TABLE texts (name TEXT PRIMARY KEY, size INTEGER, mtime_ns INTEGER,"
            " sha256 TEXT, lines TEXT, tally TEXT)"
        )
        count = 0
        for name, path in texts.find(folder):
            stat = path.stat()
            content = path.read_bytes()
            text = content.decode("utf-8")
            lines = text.replace("\r\n", "\n").replace("\r", "\n").removesuffix("\n").split("\n")
            db.execute(
                "INSERT INTO texts VALUES (?, ?, ?, ?, ?, ?)",
                (
                    name,
                    stat.st_size,
                    stat.st_mtime_ns,
                    hashlib.sha256(content).hexdigest(),
                    json.dumps(lines if text else []),
                    json.dumps(tally(text)),
                ),
            )
            count += 1
        db.execute(f"PRAGMA user_version = {FORMAT_VERSION}")
        db.execute("COMMIT")
    return count


def read(folder: Path) -> dict[str, Counter[str]] | None:
    """The tally of each text in the index of `folder`, by name, or None without an index."""
    path = folder / ".wordtally" / "index.db"
    if not path.is_file():
        return None
    # `mode=rw` never creates the file, and can still roll back what a cut-off run left.
    with closing(sqlite3.connect(f"{path.resolve().as_uri()}?mode=rw", uri=True)) as db:
        # The version is set in the transaction that writes the index, so 0 means never written.
        if db.execute("PRAGMA user_version").fetchone()[0] == 0:
            return None
        rows = db.execute("SELECT name, tally FROM texts").fetchall()
    return {name: Counter(json.loads(counts)) for name, counts in rows}
