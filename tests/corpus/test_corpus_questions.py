from collections import Counter

import pytest

from wordtally.corpus import questions

NOTES = {"a.txt": Counter(cat=2, dog=1), "b.txt": Counter(dog=1, bird=1)}


def test_keywords_of_the_same_weight_come_in_alphabetical_order() -> None:
    (text,) = questions.keywords({"a.txt": Counter(["pear", "fig", "kiwi"])})
    assert [keyword.word for keyword in text.keywords] == ["fig", "kiwi", "pear"]


def test_keywords_weighs_each_word_of_each_text() -> None:
    a, b = questions.keywords(NOTES)
    assert (a.name, [keyword.word for keyword in a.keywords]) == ("a.txt", ["cat", "dog"])
    assert [keyword.weight for keyword in a.keywords] == pytest.approx([0.93698, 0.33333], abs=1e-5)
    assert (b.name, [keyword.word for keyword in b.keywords]) == ("b.txt", ["bird", "dog"])
    assert [keyword.weight for keyword in b.keywords] == pytest.approx([0.70273, 0.5], abs=1e-5)


def test_keywords_of_a_text_without_a_word_are_none() -> None:
    assert questions.keywords({"a.txt": Counter()}) == [questions.TextKeywords("a.txt", [])]


def test_keywords_orders_weights_before_they_are_rounded() -> None:
    (text,) = questions.keywords({"a.txt": Counter(a=100_000, b=100_001)})
    first, second = text.keywords
    assert (first.word, second.word) == ("b", "a")
    assert round(first.weight, 4) == round(second.weight, 4)


def test_alike_orders_overlaps_before_they_are_rounded() -> None:
    own = [f"w{number}" for number in range(1000)]
    tallies = {
        "n.txt": Counter(own),
        "a.txt": Counter([*own[:500], "other"]),
        "b.txt": Counter(own[:500]),
    }
    first, second = questions.alike(tallies, "n.txt")
    assert (first.name, second.name) == ("b.txt", "a.txt")
    assert round(first.overlap, 3) == round(second.overlap, 3)


def test_alike_is_the_share_of_the_distinct_words_of_either_that_both_have() -> None:
    (other,) = questions.alike(NOTES, "a.txt")
    assert other.name == "b.txt"
    assert other.overlap == pytest.approx(1 / 3)
    tallies = {"a.txt": Counter("abc"), "b.txt": Counter("bcd")}
    assert questions.alike(tallies, "a.txt") == [questions.Overlap("b.txt", 0.5)]


def test_alike_puts_texts_of_the_same_overlap_in_order_of_name() -> None:
    tallies = {name: Counter(["fig"]) for name in ["c.txt", "d.txt", "b.txt", "a.txt"]}
    assert [found.name for found in questions.alike(tallies, "c.txt")] == [
        "a.txt",
        "b.txt",
        "d.txt",
    ]


def test_alike_of_two_texts_without_a_word_is_nothing() -> None:
    tallies: dict[str, Counter[str]] = {"a.txt": Counter(), "b.txt": Counter()}
    assert questions.alike(tallies, "a.txt") == [questions.Overlap("b.txt", 0.0)]
