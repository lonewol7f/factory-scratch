from pathlib import Path

import pytest

from wordtally.longest import main


def _run(tmp_path: Path, content: str, capsys: pytest.CaptureFixture[str]) -> str:
    path = tmp_path / "note.txt"
    path.write_text(content, encoding="utf-8")
    assert main([str(path)]) == 0
    return capsys.readouterr().out


def test_prints_longest_word_and_length(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(tmp_path, "one three seven two", capsys) == "three 5\n"


def test_earlier_word_wins_a_tie(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(tmp_path, "a seven three two", capsys) == "seven 5\n"


def test_word_follows_glossary_rule(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(tmp_path, "hi, Don't-STOP! a1b2", capsys) == "don't 5\n"


def test_digits_and_apostrophes_count_in_length(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, "abc, R2D2's!", capsys) == "r2d2's 6\n"


@pytest.mark.parametrize("content", ["", "  \n", "... !? --"])
def test_no_words_prints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], content: str
) -> None:
    assert _run(tmp_path, content, capsys) == ""


def test_unreadable_file_reports_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "missing.txt"
    assert main([str(path)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"longest: can't read {path}: No such file or directory\n"


def test_runs_as_a_module(tmp_path: Path) -> None:
    import subprocess
    import sys

    path = tmp_path / "note.txt"
    path.write_text("one three", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.longest", str(path)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout == "three 5\n"
