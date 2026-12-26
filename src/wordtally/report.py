"""Turning tallies into what the command prints, as text and as JSON."""

import json
from collections import Counter


def _summary(counts: Counter[str]) -> str:
    return f"{sum(counts.values())} words, {len(counts)} distinct"


def as_text(
    files: list[tuple[str, Counter[str]]],
    total: Counter[str],
    top: list[tuple[str, int]] | None,
    *,
    several: bool,
) -> list[str]:
    """The lines to print. With `several` paths given: a line per file, then the total's."""
    if several:
        lines = [f"{path}: {_summary(counts)}" for path, counts in files]
        lines.append(f"total: {_summary(total)}")
    elif files:
        lines = [_summary(total)]
    else:
        lines = []
    lines += [f"{count} {word}" for word, count in top or []]
    return lines


def _numbers(counts: Counter[str]) -> dict[str, int]:
    return {"words": sum(counts.values()), "distinct": len(counts)}


def as_json(
    files: list[tuple[str, Counter[str]]],
    total: Counter[str],
    top: list[tuple[str, int]] | None,
) -> str:
    """One JSON object on one line: each file's numbers, the total's and, if asked for, `top`."""
    result: dict[str, object] = {
        "files": [{"path": path, **_numbers(counts)} for path, counts in files],
        "total": _numbers(total),
    }
    if top is not None:
        result["top"] = [{"word": word, "count": count} for word, count in top]
    return json.dumps(result, ensure_ascii=False)
