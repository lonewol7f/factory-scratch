"""Writing a comparison as JSON."""

import json
from pathlib import Path

from wordtally.compare.amount import shown
from wordtally.compare.comparison import Comparison, TextSize, WordAmount


def as_json(comparison: Comparison, old_path: Path, new_path: Path, show: int | None) -> str:
    """`comparison` as one JSON object on one line, with its lists when `show` limits them."""
    answer: dict[str, object] = {
        "old": _text(old_path, comparison.old),
        "new": _text(new_path, comparison.new),
        "shared": comparison.shared,
        "only_in_old": comparison.only_in_old,
        "only_in_new": comparison.only_in_new,
        "overlap": comparison.overlap,
    }
    if show is not None:
        lists = comparison.lists.first(show)
        answer["lists"] = {
            "only_in_old": [_alone(entry) for entry in lists.only_in_old],
            "only_in_new": [_alone(entry) for entry in lists.only_in_new],
            "changed_most": [
                {"word": entry.word, "old": shown(entry.old), "new": shown(entry.new)}
                for entry in lists.changed_most
            ],
        }
    return json.dumps(answer, ensure_ascii=False) + "\n"


def _text(path: Path, size: TextSize) -> dict[str, object]:
    return {"path": str(path), "words": size.words, "distinct": size.distinct}


def _alone(entry: WordAmount) -> dict[str, object]:
    return {"word": entry.word, "count": shown(entry.amount)}
