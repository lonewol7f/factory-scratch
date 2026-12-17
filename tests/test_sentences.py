from wordtally.sentences import count_sentences


def test_each_end_mark_closes_a_sentence() -> None:
    assert count_sentences("One. Two! Three?") == 3


def test_trailing_text_with_a_word_is_one_more_sentence() -> None:
    assert count_sentences("One. Two") == 2


def test_empty_text_has_no_sentences() -> None:
    assert count_sentences("") == 0


def test_trailing_text_without_a_word_adds_nothing() -> None:
    assert count_sentences("One. ") == 1


def test_trailing_underscores_hold_no_word() -> None:
    assert count_sentences("One. _") == 1


def test_a_mark_inside_a_token_ends_no_sentence() -> None:
    assert count_sentences("Pi is 3.14 today.") == 1
