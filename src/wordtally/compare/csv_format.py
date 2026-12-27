"""Writing a comparison as CSV."""

import csv
import io

from wordtally.compare.amount import shown
from wordtally.compare.comparison import Comparison


def as_csv(comparison: Comparison) -> str:
    """Every word of either text, one per row, with its count or rate in each and the change."""
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["word", "old", "new", "change"])
    for entry in comparison.every_word:
        writer.writerow([entry.word, shown(entry.old), shown(entry.new), shown(entry.change)])
    return output.getvalue()
