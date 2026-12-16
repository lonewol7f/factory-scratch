import subprocess
import sys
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


def test_unreadable_file_reports_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"widths: can't read {missing}\n"


def test_blank_lines_count_toward_the_average(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("ab\n\nabcd\n", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "longest 4, average 2.0\n"


def test_average_is_shown_with_one_decimal(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("a\nbb\nbb\n", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "longest 2, average 1.7\n"


def test_runs_as_a_module(tmp_path: Path) -> None:
    text = tmp_path / "note.txt"
    text.write_text("one\nthree\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.widths", str(text)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert result.stdout == "longest 5, average 4.0\n"
