from pathlib import Path

import pytest

from wordtally.repeats import main


def _run(tmp_path: Path, text: str, capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    path = tmp_path / "note.txt"
    path.write_text(text, encoding="utf-8")
    code = main([str(path)])
    return code, capsys.readouterr().out


def test_lists_each_repeat_with_the_line_of_the_second_word(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, "The the cat sat\nsat down\n", capsys) == (0, "1: the\n2: sat\n")


def test_prints_nothing_without_a_repeated_word(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, "the cat sat\n", capsys) == (0, "")


def test_compares_without_regard_to_case_and_prints_lower_case(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, "Cat CAT\n", capsys) == (0, "1: cat\n")


def test_a_repeat_over_a_line_end_is_numbered_by_the_second_word(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, "one cat\ncat two\n", capsys) == (0, "2: cat\n")


def test_a_word_typed_three_times_is_listed_twice(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, "go go go\n", capsys) == (0, "1: go\n1: go\n")


def test_punctuation_separates_words(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(tmp_path, "cat, cat.\n", capsys) == (0, "1: cat\n")


def test_unreadable_file_reports_on_stderr_and_returns_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "missing.txt"
    assert main([str(path)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"repeats: can't read {path}\n"
