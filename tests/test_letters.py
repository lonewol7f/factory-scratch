import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.letters import main


def test_lists_the_most_common_letters(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Banana bread!", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "a 4\nb 2\nn 2\nd 1\ne 1\n"


def test_counts_upper_and_lower_case_together_and_only_a_to_z(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Aa 1 a! é ß", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "a 3\n"


def test_lists_five_letters_at_most_with_ties_alphabetical(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("fedcba", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "a 1\nb 1\nc 1\nd 1\ne 1\n"


def test_a_file_with_few_letters_lists_only_those(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("zzy", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "z 2\ny 1\n"


def test_a_file_without_letters_prints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == ""


def test_a_missing_file_is_reported_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "nope.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"letters: can't read {missing}: No such file or directory\n"


def test_runs_as_a_module(tmp_path: Path) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Banana bread!", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.letters", str(text)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert result.stdout == "a 4\nb 2\nn 2\nd 1\ne 1\n"
