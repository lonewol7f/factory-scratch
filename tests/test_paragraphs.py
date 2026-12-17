from wordtally.paragraphs import count_paragraphs


def test_paragraphs_are_separated_by_blank_lines() -> None:
    assert count_paragraphs("a\n\nb\n \nc") == 3
    assert count_paragraphs("a\nb") == 1
    assert count_paragraphs("a\n\n\n\nb\n\n") == 2
    assert count_paragraphs("") == 0
