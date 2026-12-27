"""Writing a comparison as lines of text."""

from wordtally.compare.amount import shown
from wordtally.compare.comparison import Comparison, WordAmount


def as_text(comparison: Comparison, show: int | None = None) -> str:
    """The six figures of `comparison`, one per line, then its lists of at most `show` words."""
    old, new = comparison.old, comparison.new
    lines = [
        f"old: {old.words} words, {old.distinct} distinct",
        f"new: {new.words} words, {new.distinct} distinct",
        f"shared: {comparison.shared} distinct",
        f"only in old: {comparison.only_in_old} distinct",
        f"only in new: {comparison.only_in_new} distinct",
        f"overlap: {comparison.overlap:.3f}",
    ]
    if show is not None:
        lists = comparison.lists.first(show)
        changed = [
            f"{entry.word} {shown(entry.old)} -> {shown(entry.new)}" for entry in lists.changed_most
        ]
        lines += _section("only in old", _alone(lists.only_in_old))
        lines += _section("only in new", _alone(lists.only_in_new))
        lines += _section("changed most", changed)
    return "\n".join(lines) + "\n"


def _alone(entries: list[WordAmount]) -> list[str]:
    return [f"{shown(entry.amount)} {entry.word}" for entry in entries]


def _section(heading: str, entries: list[str]) -> list[str]:
    """A list under its heading, or `(none)` when it is empty."""
    return [f"{heading}:", *(f"  {entry}" for entry in entries or ["(none)"])]
