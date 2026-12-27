"""How the command prints what was counted."""

import json
from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class Report:
    """What one run of the command found, to be printed as text or as JSON."""

    files: list[tuple[str, Counter[str]]]
    total: Counter[str]
    top: list[tuple[str, int]] | None
    """The most common words, or None when no list was asked for."""


def numbers(counts: Counter[str]) -> dict[str, int]:
    """The words and distinct words of one tally."""
    return {"words": sum(counts.values()), "distinct": len(counts)}


def summary(counts: Counter[str]) -> str:
    """The words and distinct words of one tally, as the command words them."""
    return "{words} words, {distinct} distinct".format_map(numbers(counts))


def as_json(report: Report) -> str:
    """One line of JSON. There is no `top` key when no list was asked for."""
    result: dict[str, object] = {
        "files": [{"path": path, **numbers(counts)} for path, counts in report.files],
        "total": numbers(report.total),
    }
    if report.top is not None:
        result["top"] = [{"word": word, "count": count} for word, count in report.top]
    return json.dumps(result, ensure_ascii=False)


def as_text(report: Report, several: bool) -> list[str]:
    """The lines to print. With `several` paths given, each file has a line and a total follows."""
    if several:
        lines = [f"{path}: {summary(counts)}" for path, counts in report.files]
        lines.append(f"total: {summary(report.total)}")
    else:
        lines = [summary(report.total)]
    return lines + [f"{count} {word}" for word, count in report.top or []]
