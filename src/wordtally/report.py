"""What the command prints about its tallies."""

from collections import Counter
from typing import NamedTuple


class PathTally(NamedTuple):
    """The tally of one path, with the path as it is shown."""

    path: str
    counts: Counter[str]


def _summary(counts: Counter[str]) -> str:
    """How many words, and how many distinct words, `counts` holds."""
    return f"{sum(counts.values())} words, {len(counts)} distinct"


def one_path_text(counts: Counter[str], top: list[tuple[str, int]]) -> str:
    """What is printed for one path: its summary, then the `top` words."""
    return "\n".join([_summary(counts), *_top_lines(top)])


def several_paths_text(
    tallies: list[PathTally], total: Counter[str], top: list[tuple[str, int]]
) -> str:
    """What is printed for several paths: a line for each, the total, then the `top` words."""
    lines = [f"{path}: {_summary(counts)}" for path, counts in tallies]
    return "\n".join([*lines, f"total: {_summary(total)}", *_top_lines(top)])


def _top_lines(top: list[tuple[str, int]]) -> list[str]:
    return [f"{count} {word}" for word, count in top]
