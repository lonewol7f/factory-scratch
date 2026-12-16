import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.longest import main


def test_prints_the_longest_word_and_its_length(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("one three seven two", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "three 5\n"


def test_an_unreadable_file_is_reported_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(f"longest: can't read {missing}: ")


def test_a_file_without_words_prints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("... !?\n", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == ""


def test_runs_as_a_module(tmp_path: Path) -> None:
    text = tmp_path / "note.txt"
    text.write_text("It's a Don't-stop 2fast", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.longest", str(text)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert result.stdout == "don't 5\n"


def test_the_first_of_equally_long_words_wins_and_words_follow_the_glossary(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Hi, DON'T go; a1b2c3 stop", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "a1b2c3 6\n"
