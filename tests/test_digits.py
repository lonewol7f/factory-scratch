import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.digits import count_numbers, main


def test_count_numbers_counts_digit_only_words() -> None:
    assert count_numbers("In 1999 we had 2 cats and 3b") == 2


def test_count_numbers_of_empty_text_is_zero() -> None:
    assert count_numbers("") == 0


def test_count_numbers_skips_words_mixing_digits_and_apostrophes() -> None:
    assert count_numbers("3b b3 90's 7 '5'") == 1


def test_main_prints_the_count(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "in.txt"
    path.write_text("1 2 three 4 café", encoding="utf-8")
    assert main([str(path)]) == 0
    assert capsys.readouterr().out == "3 numbers\n"


def test_main_reports_a_missing_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "nope.txt"
    assert main([str(path)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(f"digits: can't read {path}: ")
    assert "No such file" in captured.err


def test_module_runs_as_a_command(tmp_path: Path) -> None:
    path = tmp_path / "in.txt"
    path.write_text("a 10 b 20", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.digits", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.stdout == "2 numbers\n"
    assert result.returncode == 0
