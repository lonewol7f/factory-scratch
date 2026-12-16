import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.letters import main


def _run(tmp_path: Path, capsys: pytest.CaptureFixture[str], content: str) -> tuple[int, str]:
    text = tmp_path / "note.txt"
    text.write_text(content, encoding="utf-8")
    code = main([str(text)])
    return code, capsys.readouterr().out


def test_lists_the_five_most_common_letters(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = _run(tmp_path, capsys, "Banana bread!")
    assert code == 0
    assert out == "a 4\nb 2\nn 2\nd 1\ne 1\n"


def test_counts_upper_and_lowercase_together(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, capsys, "aAa Bb") == (0, "a 3\nb 2\n")


def test_counts_only_letters_a_to_z(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(tmp_path, capsys, "x 1 2 3 .,! é ß\n\t") == (0, "x 1\n")


def test_fewer_than_five_letters_lists_those_there_are(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, capsys, "cab") == (0, "a 1\nb 1\nc 1\n")


@pytest.mark.parametrize("content", ["", "123 !?\n"])
def test_no_letters_prints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], content: str
) -> None:
    assert _run(tmp_path, capsys, content) == (0, "")


def test_unreadable_file_exits_1_with_a_message_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (f"letters: can't read {missing}: No such file or directory\n")


def test_runs_as_a_module(tmp_path: Path) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Banana bread!", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.letters", str(text)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout == "a 4\nb 2\nn 2\nd 1\ne 1\n"
