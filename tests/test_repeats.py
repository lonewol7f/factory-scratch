import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.repeats import main


def run(tmp_path: Path, text: str, capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    path = tmp_path / "in.txt"
    path.write_text(text, encoding="utf-8")
    code = main([str(path)])
    return code, capsys.readouterr().out


def test_lists_repeats_with_line_of_second_word(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = run(tmp_path, "The the cat sat\nsat down\n", capsys)
    assert (code, out) == (0, "1: the\n2: sat\n")


def test_no_repeats_prints_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run(tmp_path, "one two one two\n", capsys)
    assert (code, out) == (0, "")


def test_three_in_a_row_listed_twice(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run(tmp_path, "go go go\n", capsys)
    assert (code, out) == (0, "1: go\n1: go\n")


def test_case_is_ignored_and_output_lowercase(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = run(tmp_path, "Cat CAT\n", capsys)
    assert (code, out) == (0, "1: cat\n")


def test_punctuation_separates_words(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run(tmp_path, "the, the\n", capsys)
    assert (code, out) == (0, "1: the\n")


def test_repeat_over_line_end_uses_second_word_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = run(tmp_path, "a\n\nA b\n", capsys)
    assert (code, out) == (0, "3: a\n")


def test_unreadable_file_reports_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "missing.txt"
    code = main([str(path)])
    captured = capsys.readouterr()
    assert code == 1
    assert captured.out == ""
    assert captured.err == f"repeats: can't read {path}\n"


def test_module_runs_as_command(tmp_path: Path) -> None:
    path = tmp_path / "in.txt"
    path.write_text("hi hi\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.repeats", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert (result.returncode, result.stdout) == (0, "1: hi\n")
