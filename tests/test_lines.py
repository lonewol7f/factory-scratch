import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.lines import main


def test_counts_lines_and_blank_lines(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "note.txt"
    path.write_text("The cat sat.\n\nWhy? It ran home!\n", encoding="utf-8")
    assert main([str(path)]) == 0
    assert capsys.readouterr().out == "3 lines, 1 blank\n"


def test_counts_unterminated_last_line_and_whitespace_only_blanks(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "note.txt"
    path.write_text("a\n  \n\t\nb", encoding="utf-8")
    assert main([str(path)]) == 0
    assert capsys.readouterr().out == "4 lines, 2 blank\n"


def test_empty_file_has_no_lines(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "empty.txt"
    path.write_text("", encoding="utf-8")
    assert main([str(path)]) == 0
    assert capsys.readouterr().out == "0 lines, 0 blank\n"


def test_form_feed_inside_a_line_does_not_add_a_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "note.txt"
    path.write_text("a\fb c\n", encoding="utf-8")
    assert main([str(path)]) == 0
    assert capsys.readouterr().out == "1 lines, 0 blank\n"


def test_missing_file_reports_on_stderr(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    missing = tmp_path / "nope.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(f"lines: can't read {missing}: ")


def test_runs_as_a_module(tmp_path: Path) -> None:
    path = tmp_path / "note.txt"
    path.write_text("x\n\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.lines", str(path)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert result.stdout == "2 lines, 1 blank\n"
