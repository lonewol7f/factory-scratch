from wordtally.sentences import count_sentences


def test_counts_sentences_ended_by_marks_and_a_trailing_fragment() -> None:
    assert count_sentences("One. Two! Three?") == 3
    assert count_sentences("No end mark") == 1
    assert count_sentences("One. Two") == 2
    assert count_sentences("") == 0


def test_a_mark_not_followed_by_whitespace_does_not_end_a_sentence() -> None:
    assert count_sentences("Pi is 3.14 roughly.") == 1
    assert count_sentences("Dr. Smith") == 2
