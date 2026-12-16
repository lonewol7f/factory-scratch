from pathlib import Path

import pytest

from wordtally.repeats import main


def run(tmp_path: Path, capsys: pytest.CaptureFixture[str], text: str) -> tuple[int, str]:
    path = tmp_path / "note.txt"
    path.write_text(text, encoding="utf-8")
    code = main([str(path)])
    return code, capsys.readouterr().out


def test_lists_each_repeat_with_the_line_of_the_second_word(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tmp_path, capsys, "The the cat sat\nsat down\n") == (0, "1: the\n2: sat\n")


def test_unreadable_file_reports_on_stderr_and_returns_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "missing.txt"
    assert main([str(path)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"repeats: can't read {path}\n"


def test_text_without_repeats_prints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tmp_path, capsys, "the cat sat\n") == (0, "")


def test_a_triple_is_listed_twice_in_lower_case(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tmp_path, capsys, "Go GO go\n") == (0, "1: go\n1: go\n")


def test_punctuation_separates_words(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(tmp_path, capsys, "A cat. Cat\n") == (0, "1: cat\n")
