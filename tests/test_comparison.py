from collections import Counter

from wordtally.compare.comparison import compare


def test_two_tallies_without_a_word_have_no_overlap() -> None:
    comparison = compare(Counter(), Counter())
    assert comparison.overlap == 0.0
    assert (comparison.shared, comparison.only_in_old, comparison.only_in_new) == (0, 0, 0)


def test_a_tally_compared_with_itself_overlaps_fully() -> None:
    counts = Counter({"the": 3, "cat": 2})
    assert compare(counts, counts).overlap == 1.0


def test_the_overlap_is_rounded_to_three_decimal_places() -> None:
    assert compare(Counter(["a", "b"]), Counter(["a", "b", "c"])).overlap == 0.667
