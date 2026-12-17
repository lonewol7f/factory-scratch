import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.letters import main


def test_lists_the_most_common_letters_case_ignored_with_alphabetical_ties(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Banana bread!", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "a 4\nb 2\nn 2\nd 1\ne 1\n"


def test_lists_fewer_than_five_when_there_are_fewer_letters(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("aab", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "a 2\nb 1\n"


@pytest.mark.parametrize("content", ["", "123 !?", "éß", "Kİ"])
def test_a_file_without_letters_prints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], content: str
) -> None:
    text = tmp_path / "note.txt"
    text.write_text(content, encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == ""


def test_an_unreadable_file_reports_on_stderr_and_returns_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"letters: can't read {missing}: No such file or directory\n"


def test_runs_as_a_module_and_exits_with_its_status(tmp_path: Path) -> None:
    text = tmp_path / "note.txt"
    text.write_text("aab", encoding="utf-8")
    ok = subprocess.run(
        [sys.executable, "-m", "wordtally.letters", str(text)], capture_output=True, text=True
    )
    assert (ok.returncode, ok.stdout) == (0, "a 2\nb 1\n")
    bad = subprocess.run(
        [sys.executable, "-m", "wordtally.letters", str(tmp_path / "nope")],
        capture_output=True,
        text=True,
    )
    assert bad.returncode == 1
