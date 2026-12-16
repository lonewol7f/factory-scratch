import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.lines import main


def _run(tmp_path: Path, content: str, capsys: pytest.CaptureFixture[str]) -> str:
    text = tmp_path / "note.txt"
    text.write_bytes(content.encode("utf-8"))
    assert main([str(text)]) == 0
    return capsys.readouterr().out


def test_counts_lines_and_blank_lines(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = _run(tmp_path, "The cat sat.\n\nWhy? It ran home!\n", capsys)
    assert out == "3 lines, 1 blank\n"


def test_whitespace_only_line_is_blank(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(tmp_path, "a\n  \n\t\nb\n", capsys) == "4 lines, 2 blank\n"


def test_last_line_without_newline_counts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, "a\nb", capsys) == "2 lines, 0 blank\n"


def test_form_feed_inside_a_line_does_not_start_a_new_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, "a\fb\n", capsys) == "1 lines, 0 blank\n"


def test_empty_file_has_no_lines(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(tmp_path, "", capsys) == "0 lines, 0 blank\n"


def test_missing_file_reports_on_stderr_and_returns_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "nope.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"lines: can't read {missing}: No such file or directory\n"


def test_runs_as_a_module(tmp_path: Path) -> None:
    text = tmp_path / "note.txt"
    text.write_text("a\n\nb\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.lines", str(text)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert result.stdout == "3 lines, 1 blank\n"
