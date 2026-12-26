"""What the command prints about its tallies."""

import json
from collections import Counter
from typing import NamedTuple


class PathTally(NamedTuple):
    """The tally of one path, with the path as it is shown."""

    path: str
    counts: Counter[str]


def _words_and_distinct(counts: Counter[str]) -> dict[str, int]:
    """How many words, and how many distinct words, `counts` holds."""
    return {"words": counts.total(), "distinct": len(counts)}


def _summary(counts: Counter[str]) -> str:
    """The words and distinct words of `counts`, as text."""
    return "{words} words, {distinct} distinct".format(**_words_and_distinct(counts))


def one_path_text(counts: Counter[str], top: list[tuple[str, int]]) -> str:
    """What is printed for one path: its summary, then the `top` words."""
    return "\n".join([_summary(counts), *_top_lines(top)])


def several_paths_text(
    tallies: list[PathTally], total: Counter[str], top: list[tuple[str, int]]
) -> str:
    """What is printed for several paths: a line for each, the total, then the `top` words."""
    lines = [f"{path}: {_summary(counts)}" for path, counts in tallies]
    return "\n".join([*lines, f"total: {_summary(total)}", *_top_lines(top)])


def as_json(
    tallies: list[PathTally], total: Counter[str], top: list[tuple[str, int]] | None
) -> str:
    """What `--json` prints, for one path as for several: one JSON object on one line.

    It has a `top` key unless `top` is None.
    """
    report: dict[str, object] = {
        "files": [{"path": path, **_words_and_distinct(counts)} for path, counts in tallies],
        "total": _words_and_distinct(total),
    }
    if top is not None:
        report["top"] = [{"word": word, "count": count} for word, count in top]
    return json.dumps(report, ensure_ascii=False)


def _top_lines(top: list[tuple[str, int]]) -> list[str]:
    return [f"{count} {word}" for word, count in top]
