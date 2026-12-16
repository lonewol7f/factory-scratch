import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.letters import main


def test_lists_the_five_most_common_letters_with_ties_alphabetical(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Banana bread!", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "a 4\nb 2\nn 2\nd 1\ne 1\n"


def test_counts_only_letters_and_lists_fewer_than_five(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Aa 12 b! é\n", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "a 2\nb 1\n"


def test_file_without_letters_prints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("123 !?\n", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == ""


def test_empty_file_prints_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "empty.txt"
    text.write_text("", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == ""


def test_runs_as_a_module(tmp_path: Path) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Banana bread!", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.letters", str(text)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert result.stdout == "a 4\nb 2\nn 2\nd 1\ne 1\n"


def test_unreadable_file_reports_on_stderr_and_returns_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"letters: can't read {missing}: No such file or directory\n"
