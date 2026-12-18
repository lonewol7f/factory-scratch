from pathlib import Path

import pytest

from wordtally.cli import main


def _run(tmp_path: Path, capsys: pytest.CaptureFixture[str], content: str, *args: str) -> str:
    text = tmp_path / "note.txt"
    text.write_text(content, encoding="utf-8")
    assert main([*args, str(text)]) == 0
    return capsys.readouterr().out


def test_accented_letters_stay_inside_the_word(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = _run(tmp_path, capsys, "caf\u00e9 na\u00efve", "--top", "2")
    assert out == "2 words, 2 distinct\n1 caf\u00e9\n1 na\u00efve\n"


def test_accented_capitals_are_lowercased(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = _run(tmp_path, capsys, "caf\u00e9 CAF\u00c9", "--top", "1")
    assert out == "2 words, 1 distinct\n2 caf\u00e9\n"


def test_letters_of_other_alphabets_belong_to_the_word(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = _run(tmp_path, capsys, "Stra\u00dfe \u041c\u043e\u0441\u043a\u0432\u0430")
    assert out == "2 words, 2 distinct\n"


def test_combining_accent_equals_single_character(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = _run(tmp_path, capsys, "caf\u00e9 cafe\u0301")
    assert out == "2 words, 1 distinct\n"


def test_capital_whose_lowercase_holds_a_combining_mark_does_not_split(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = _run(tmp_path, capsys, "\u0130stanbul")
    assert out == "1 words, 1 distinct\n"


def test_min_length_counts_accented_letters_as_letters(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = _run(tmp_path, capsys, "caf\u00e9 \u00e9t\u00e9", "--min-length", "4")
    assert out == "1 words, 1 distinct\n"


def test_min_length_counts_a_combining_accent_form_as_one_letter(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = _run(tmp_path, capsys, "cafe\u0301 \u00e9t\u00e9", "--min-length", "4")
    assert out == "1 words, 1 distinct\n"


def test_a_mark_with_no_letter_before_it_separates_words(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = _run(tmp_path, capsys, "I \u2764\ufe0f you")
    assert out == "2 words, 2 distinct\n"


def test_number_symbols_are_not_letters(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = _run(tmp_path, capsys, "x\u00b2 \u00bd")
    assert out == "1 words, 1 distinct\n"


def test_min_length_does_not_count_combining_marks(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = _run(tmp_path, capsys, "\u0130stanbul", "--min-length", "9")
    assert out == "0 words, 0 distinct\n"


def test_non_letters_behave_as_before(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(tmp_path, capsys, "don't snake_case 42") == "4 words, 4 distinct\n"
