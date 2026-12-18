from pathlib import Path

import pytest

from wordtally.cli import main


def test_counts_words_and_distinct_words(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("The cat sat. The cat ran!", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "6 words, 4 distinct\n"


def test_top_lists_the_most_common_words_after_the_summary(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("The cat sat. The cat ran!", encoding="utf-8")
    assert main(["--top", "2", str(text)]) == 0
    assert capsys.readouterr().out == "6 words, 4 distinct\n2 cat\n2 the\n"


def test_top_breaks_ties_alphabetically(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "note.txt"
    text.write_text("The cat sat. The cat ran!", encoding="utf-8")
    assert main(["--top", "4", str(text)]) == 0
    assert capsys.readouterr().out == "6 words, 4 distinct\n2 cat\n2 the\n1 ran\n1 sat\n"


def test_top_larger_than_the_distinct_words_lists_every_word_once(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("The cat sat. The cat ran!", encoding="utf-8")
    assert main(["--top", "10", str(text)]) == 0
    assert capsys.readouterr().out == "6 words, 4 distinct\n2 cat\n2 the\n1 ran\n1 sat\n"


@pytest.mark.parametrize("n", ["0", "-3"])
def test_top_below_one_is_a_usage_error(
    n: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("The cat sat. The cat ran!", encoding="utf-8")
    with pytest.raises(SystemExit) as exit_info:
        main(["--top", n, str(text)])
    assert exit_info.value.code == 2
    captured = capsys.readouterr()
    assert "usage:" in captured.err
    assert captured.out == ""


def test_a_missing_file_is_an_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([str(tmp_path / "absent.txt")]) == 1
    assert "can't read" in capsys.readouterr().err


SHORT_WORDS_TEXT = "The cat sat on the sofa. The cat ran home!"


def test_min_length_leaves_out_short_words_from_the_summary(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text(SHORT_WORDS_TEXT, encoding="utf-8")
    assert main(["--min-length", "4", str(text)]) == 0
    assert capsys.readouterr().out == "2 words, 2 distinct\n"


def test_min_length_applies_to_the_top_list(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text(SHORT_WORDS_TEXT, encoding="utf-8")
    assert main(["--min-length", "4", "--top", "1", str(text)]) == 0
    assert capsys.readouterr().out == "2 words, 2 distinct\n1 home\n"


def test_min_length_longer_than_every_word_leaves_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text(SHORT_WORDS_TEXT, encoding="utf-8")
    assert main(["--min-length", "20", "--top", "3", str(text)]) == 0
    assert capsys.readouterr().out == "0 words, 0 distinct\n"


@pytest.mark.parametrize("n", ["0", "-3"])
def test_min_length_below_one_is_a_usage_error(
    n: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text(SHORT_WORDS_TEXT, encoding="utf-8")
    with pytest.raises(SystemExit) as exit_info:
        main(["--min-length", n, str(text)])
    assert exit_info.value.code == 2
    captured = capsys.readouterr()
    assert "usage:" in captured.err
    assert "must be at least 1" in captured.err
    assert captured.out == ""


def run_on(tmp_path: Path, capsys: pytest.CaptureFixture[str], content: str, *args: str) -> str:
    text = tmp_path / "note.txt"
    text.write_text(content, encoding="utf-8")
    assert main([*args, str(text)]) == 0
    return capsys.readouterr().out


def test_accented_letters_stay_inside_the_word(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_on(tmp_path, capsys, "café naïve") == "2 words, 2 distinct\n"


def test_top_lists_accented_words_whole(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = run_on(tmp_path, capsys, "café naïve", "--top", "2")
    assert out == "2 words, 2 distinct\n1 café\n1 naïve\n"


def test_accented_capitals_are_lowercased(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run_on(tmp_path, capsys, "café CAFÉ", "--top", "1")
    assert out == "2 words, 1 distinct\n2 café\n"


def test_letters_of_other_alphabets_belong_to_the_word(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_on(tmp_path, capsys, "Straße Москва") == "2 words, 2 distinct\n"


def test_combining_accent_is_the_same_word_as_the_single_character(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run_on(tmp_path, capsys, "caf\u00e9 cafe\u0301")
    assert out == "2 words, 1 distinct\n"


def test_a_capital_whose_lowercase_holds_a_combining_mark_does_not_split(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_on(tmp_path, capsys, "\u0130stanbul") == "1 words, 1 distinct\n"


def test_min_length_counts_a_single_character_accent_once(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run_on(tmp_path, capsys, "caf\u00e9 \u00e9t\u00e9", "--min-length", "4")
    assert out == "1 words, 1 distinct\n"


def test_min_length_counts_a_combining_accent_once(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run_on(tmp_path, capsys, "cafe\u0301 e\u0301te\u0301", "--min-length", "4")
    assert out == "1 words, 1 distinct\n"


def test_non_letters_behave_as_before(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_on(tmp_path, capsys, "don't snake_case 42") == "4 words, 4 distinct\n"


def test_a_mark_that_follows_no_letter_does_not_make_a_word(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_on(tmp_path, capsys, "I \u2764\ufe0f tea") == "2 words, 2 distinct\n"


def test_min_length_does_not_count_combining_marks(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run_on(tmp_path, capsys, "\u0130stanbul", "--min-length", "9")
    assert out == "0 words, 0 distinct\n"
