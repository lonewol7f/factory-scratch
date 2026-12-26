"""Writing the comparing's answer in each of the command's formats."""

import csv
import io
import json
from pathlib import Path

from wordtally.compare.comparison import Comparison, Lists


def _shown(value: float) -> str:
    """A count as a whole number, a rate to one decimal place."""
    return f"{value:.1f}" if isinstance(value, float) else str(value)


def _lists_as_text(lists: Lists) -> str:
    """The three lists, each under its heading."""
    blocks = {
        "only in old": [f"{_shown(e.value)} {e.word}" for e in lists.only_in_old],
        "only in new": [f"{_shown(e.value)} {e.word}" for e in lists.only_in_new],
        "changed most": [
            f"{c.word} {_shown(c.old)} -> {_shown(c.new)}" for c in lists.changed_most
        ],
    }
    return "".join(
        f"{heading}:\n" + "".join(f"  {line}\n" for line in lines or ["(none)"])
        for heading, lines in blocks.items()
    )


def as_text(figures: Comparison) -> str:
    """The six lines, then the lists when the answer has them."""
    six_lines = (
        f"old: {figures.old_words} words, {figures.old_distinct} distinct\n"
        f"new: {figures.new_words} words, {figures.new_distinct} distinct\n"
        f"shared: {figures.shared} distinct\n"
        f"only in old: {figures.only_in_old} distinct\n"
        f"only in new: {figures.only_in_new} distinct\n"
        f"overlap: {figures.overlap:.3f}\n"
    )
    return six_lines + ("" if figures.lists is None else _lists_as_text(figures.lists))


def _figure(value: float) -> float:
    """A count as it is, a rate rounded to one decimal place."""
    return round(value, 1) if isinstance(value, float) else value


def _lists_as_json(lists: Lists) -> dict[str, object]:
    return {
        "only_in_old": [{"word": e.word, "count": _figure(e.value)} for e in lists.only_in_old],
        "only_in_new": [{"word": e.word, "count": _figure(e.value)} for e in lists.only_in_new],
        "changed_most": [
            {"word": c.word, "old": _figure(c.old), "new": _figure(c.new)}
            for c in lists.changed_most
        ],
    }


def as_json(figures: Comparison, old: Path, new: Path) -> str:
    """One JSON object on one line. `old` and `new` are the paths of the two texts."""
    answer: dict[str, object] = {
        "old": {"path": str(old), "words": figures.old_words, "distinct": figures.old_distinct},
        "new": {"path": str(new), "words": figures.new_words, "distinct": figures.new_distinct},
        "shared": figures.shared,
        "only_in_old": figures.only_in_old,
        "only_in_new": figures.only_in_new,
        "overlap": round(figures.overlap, 3),
    }
    if figures.lists is not None:
        answer["lists"] = _lists_as_json(figures.lists)
    return json.dumps(answer, ensure_ascii=False) + "\n"


def as_csv(figures: Comparison) -> str:
    """Every word of either text with its two counts and the change between them."""
    words = figures.counts if figures.rates is None else figures.rates
    if words is None:
        raise ValueError("CSV needs an answer that has every word")
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["word", "old", "new", "change"])
    for c in words:
        change = c.new - c.old
        # "z" writes a fall too small to show as 0.0, not -0.0.
        shown_change = f"{change:z.1f}" if isinstance(change, float) else change
        writer.writerow([c.word, _shown(c.old), _shown(c.new), shown_change])
    return output.getvalue()
