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


def test_the_largest_change_comes_first_whichever_way_it_went() -> None:
    old = Counter({"up": 1, "down": 5, "zebra": 1, "apple": 2, "same": 4})
    new = Counter({"up": 4, "down": 3, "zebra": 2, "apple": 1, "same": 4})
    changed = compare(old, new).lists.changed_most
    assert [(change.word, change.old, change.new) for change in changed] == [
        ("up", 1, 4),
        ("down", 5, 3),
        ("apple", 2, 1),
        ("zebra", 1, 2),
    ]


def test_words_only_one_tally_has_come_most_common_first_then_alphabetically() -> None:
    lists = compare(Counter({"pear": 1, "fig": 1, "kiwi": 2}), Counter({"yam": 1, "bean": 1})).lists
    assert [(entry.amount, entry.word) for entry in lists.only_in_old] == [
        (2, "kiwi"),
        (1, "fig"),
        (1, "pear"),
    ]
    assert [(entry.amount, entry.word) for entry in lists.only_in_new] == [(1, "bean"), (1, "yam")]


def test_words_whose_rates_changed_by_exactly_the_same_amount_come_alphabetically() -> None:
    # "fell" went from 1/6 to 1/8 and "grew" from 2/6 to 3/8: both changed by 1/24 of their text.
    old = Counter({"fell": 1, "grew": 2, "old": 3})
    new = Counter({"fell": 1, "grew": 3, "new": 4})
    changed = compare(old, new, by_rate=True).lists.changed_most
    assert [change.word for change in changed] == ["fell", "grew"]
