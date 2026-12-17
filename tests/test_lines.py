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


def test_unreadable_file_reports_on_stderr_and_returns_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(f"lines: can't read {missing}: ")


def test_module_runs_as_a_command_with_main_exit_code(tmp_path: Path) -> None:
    text = tmp_path / "note.txt"
    text.write_text("a\n \nb", encoding="utf-8")
    ok = subprocess.run(
        [sys.executable, "-m", "wordtally.lines", str(text)], capture_output=True, text=True
    )
    assert (ok.returncode, ok.stdout) == (0, "3 lines, 1 blank\n")
    bad = subprocess.run(
        [sys.executable, "-m", "wordtally.lines", str(tmp_path / "nope")],
        capture_output=True,
        text=True,
    )
    assert bad.returncode == 1


def test_whitespace_only_lines_are_blank(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("a\n  \n\t\nb\n", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "4 lines, 2 blank\n"


def test_last_line_without_newline_counts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("a\nb", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "2 lines, 0 blank\n"


def test_characters_that_are_not_newlines_do_not_add_lines(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("a\x0cb\x85c d\n", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "1 lines, 0 blank\n"


def test_empty_file_has_no_lines(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "note.txt"
    text.write_text("", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "0 lines, 0 blank\n"
