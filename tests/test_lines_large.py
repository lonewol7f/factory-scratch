import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.lines import main

LINE = b"some text here\n"
BIG = LINE * (1_000_000 // len(LINE) + 10)
BIG_LINES = BIG.count(b"\n")


def test_large_invalid_utf8_reports_only_the_one_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    bad = tmp_path / "big.txt"
    bad.write_bytes(BIG + b"\xff\xfe\n")
    assert main([str(bad)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(f"lines: can't read {bad}: ")
    assert captured.err.count("\n") == 1


def test_large_valid_file_is_counted_with_nothing_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    big = tmp_path / "big.txt"
    big.write_bytes(BIG + b"\n")
    assert main([str(big)]) == 0
    captured = capsys.readouterr()
    assert captured.out == f"{BIG_LINES + 1} lines, 1 blank\n"
    assert captured.err == ""


def test_large_file_name_with_shell_characters_runs_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    Path("big;touch PWNED").write_bytes(BIG)
    assert main(["big;touch PWNED"]) == 0
    assert capsys.readouterr().out == f"{BIG_LINES} lines, 0 blank\n"
    assert not Path("PWNED").exists()


def test_large_file_name_with_a_space_is_counted(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    big = tmp_path / "big file.txt"
    big.write_bytes(BIG)
    assert main([str(big)]) == 0
    captured = capsys.readouterr()
    assert captured.out == f"{BIG_LINES} lines, 0 blank\n"
    assert captured.err == ""


def test_large_file_runs_as_a_module_with_only_counts(tmp_path: Path) -> None:
    big = tmp_path / "big.txt"
    big.write_bytes(BIG)
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.lines", str(big)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert (result.returncode, result.stdout, result.stderr) == (
        0,
        f"{BIG_LINES} lines, 0 blank\n",
        "",
    )
