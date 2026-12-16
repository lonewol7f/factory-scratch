import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.letters import main


def _run(tmp_path: Path, content: str, capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    text = tmp_path / "note.txt"
    text.write_text(content, encoding="utf-8")
    code = main([str(text)])
    return code, capsys.readouterr().out


def test_lists_the_five_most_common_letters_with_ties_alphabetical(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = _run(tmp_path, "Banana bread!", capsys)
    assert code == 0
    assert out == "a 4\nb 2\nn 2\nd 1\ne 1\n"


def test_upper_and_lower_case_count_together(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = _run(tmp_path, "aAaB", capsys)
    assert code == 0
    assert out == "a 3\nb 1\n"


def test_fewer_than_five_letters_lists_only_those(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = _run(tmp_path, "aab", capsys)
    assert code == 0
    assert out == "a 2\nb 1\n"


@pytest.mark.parametrize("content", ["", "123 !?", "éè", "Kİ"])
def test_a_file_without_letters_prints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], content: str
) -> None:
    code, out = _run(tmp_path, content, capsys)
    assert code == 0
    assert out == ""


def test_an_unreadable_file_returns_1_and_reports_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"letters: can't read {missing}: No such file or directory\n"


def test_runs_as_a_module(tmp_path: Path) -> None:
    text = tmp_path / "note.txt"
    text.write_text("aab", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.letters", str(text)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert result.stdout == "a 2\nb 1\n"
