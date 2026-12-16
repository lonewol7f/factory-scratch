from pathlib import Path

import pytest

from wordtally.widths import main


def test_prints_longest_and_average_line_length(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("one\nthree\n", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "longest 5, average 4.0\n"


def test_empty_file_prints_zeros(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "empty.txt"
    text.write_text("", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "longest 0, average 0.0\n"


def test_blank_lines_count_toward_the_average(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "blank.txt"
    text.write_text("abcd\n\n", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "longest 4, average 2.0\n"


def test_missing_file_reports_and_returns_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "nope.txt"
    assert main([str(missing)]) == 1
    assert capsys.readouterr().err == f"widths: can't read {missing}\n"
