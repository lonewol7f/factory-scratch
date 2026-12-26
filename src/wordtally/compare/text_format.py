"""Writing a comparison as lines of text."""

from wordtally.compare.comparison import Amount, Comparison, WordAmount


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
        lists = comparison.lists
        changed = [
            f"{entry.word} {_shown(entry.old)} -> {_shown(entry.new)}"
            for entry in lists.changed_most[:show]
        ]
        lines += _section("only in old", _alone(lists.only_in_old[:show]))
        lines += _section("only in new", _alone(lists.only_in_new[:show]))
        lines += _section("changed most", changed)
    return "\n".join(lines) + "\n"


def _alone(entries: list[WordAmount]) -> list[str]:
    return [f"{_shown(entry.amount)} {entry.word}" for entry in entries]


def _section(heading: str, entries: list[str]) -> list[str]:
    """A list under its heading, or `(none)` when it is empty."""
    return [f"{heading}:", *(f"  {entry}" for entry in entries or ["(none)"])]


def _shown(amount: Amount) -> str:
    """A count as it is, a rate to one decimal place."""
    return str(amount) if isinstance(amount, int) else f"{float(round(amount, 1)):.1f}"
