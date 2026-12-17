import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.lines import main


def test_counts_lines_and_blank_lines(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "note.txt"
    text.write_text("The cat sat.\n\nWhy? It ran home!\n", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "3 lines, 1 blank\n"


def test_runs_as_a_module_and_exits_with_its_status(tmp_path: Path) -> None:
    text = tmp_path / "note.txt"
    text.write_text("a\nb", encoding="utf-8")
    ok = subprocess.run(
        [sys.executable, "-m", "wordtally.lines", str(text)], capture_output=True, text=True
    )
    assert (ok.returncode, ok.stdout) == (0, "2 lines, 0 blank\n")
    bad = subprocess.run(
        [sys.executable, "-m", "wordtally.lines", str(tmp_path / "nope")],
        capture_output=True,
        text=True,
    )
    assert bad.returncode == 1


def test_last_line_without_newline_counts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("a\nb", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "2 lines, 0 blank\n"


def test_whitespace_only_lines_are_blank(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("a\n  \n\t\n", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "3 lines, 2 blank\n"


def test_only_newlines_end_a_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "note.txt"
    text.write_text("a\fb c\x0bd\n", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "1 lines, 0 blank\n"


def test_empty_file_has_no_lines(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "note.txt"
    text.write_text("", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "0 lines, 0 blank\n"


def test_unreadable_file_reports_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"lines: can't read {missing}: No such file or directory\n"
