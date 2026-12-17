import pytest

from wordtally.syllables import count_syllables, main


def test_count_syllables_follows_the_vowel_group_rule() -> None:
    assert count_syllables("the") == 1
    assert count_syllables("table") == 2
    assert count_syllables("make") == 1
    assert count_syllables("syllable") == 3
    assert count_syllables("rhythm") == 1


def test_main_prints_each_word_lowercased_with_its_count(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["Table", "the"]) == 0
    assert capsys.readouterr().out == "table 2\nthe 1\n"
