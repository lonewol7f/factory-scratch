"""Writing a comparison as lines of text."""

from wordtally.compare.comparison import Comparison


def as_text(comparison: Comparison) -> str:
    """The six figures of `comparison`, one per line."""
    old, new = comparison.old, comparison.new
    return (
        f"old: {old.words} words, {old.distinct} distinct\n"
        f"new: {new.words} words, {new.distinct} distinct\n"
        f"shared: {comparison.shared} distinct\n"
        f"only in old: {comparison.only_in_old} distinct\n"
        f"only in new: {comparison.only_in_new} distinct\n"
        f"overlap: {comparison.overlap:.3f}\n"
    )
