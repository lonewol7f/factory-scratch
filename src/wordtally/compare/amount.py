"""How much a text uses a word, and how that is shown."""

from fractions import Fraction

# A word's count, or its rate per 1,000 words of the text. A rate is exact, so that ordering
# and subtracting rates never depends on rounding.
Amount = int | Fraction


def shown(amount: Amount) -> int | float:
    """`amount` as every format shows it: a count as it is, a rate to one decimal place."""
    return amount if isinstance(amount, int) else float(round(amount, 1))
