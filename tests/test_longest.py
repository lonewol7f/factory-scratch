from pathlib import Path

import pytest

from wordtally.longest import main


def test_prints_the_longest_word_and_its_length(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("one three seven two", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "three 5\n"


def test_the_first_of_several_longest_words_is_printed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("a seven eleven sevens", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "eleven 6\n"


def test_the_word_is_lowercased_without_punctuation(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text('Hi, "Don\'t" stop!', encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "don't 5\n"


def test_an_unreadable_file_reports_on_stderr_and_returns_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"longest: can't read {missing}: No such file or directory\n"


@pytest.mark.parametrize("content", ["", "  ... !!\n"])
def test_a_file_without_words_prints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], content: str
) -> None:
    text = tmp_path / "note.txt"
    text.write_text(content, encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == ""
