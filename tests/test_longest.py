import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.longest import main


def test_first_of_the_longest_words_wins(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("one three seven two", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "three 5\n"


def test_a_file_that_cant_be_read_is_reported_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"longest: can't read {missing}: No such file or directory\n"


def test_words_are_lowercased_without_punctuation(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Hello, World!", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "hello 5\n"


@pytest.mark.parametrize("content", ["", "!?"])
def test_a_file_without_words_prints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], content: str
) -> None:
    text = tmp_path / "note.txt"
    text.write_text(content, encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == ""


def test_runs_as_a_module(tmp_path: Path) -> None:
    text = tmp_path / "note.txt"
    text.write_text("one three seven two", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.longest", str(text)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout == "three 5\n"
