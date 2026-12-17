import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.lines import main


def _run(tmp_path: Path, content: str, capsys: pytest.CaptureFixture[str]) -> str:
    path = tmp_path / "f.txt"
    path.write_text(content, encoding="utf-8")
    assert main([str(path)]) == 0
    return capsys.readouterr().out


def test_counts_lines_and_blank_lines(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = _run(tmp_path, "The cat sat.\n\nWhy? It ran home!\n", capsys)
    assert out == "3 lines, 1 blank\n"


def test_empty_file_has_no_lines(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(tmp_path, "", capsys) == "0 lines, 0 blank\n"


def test_last_line_without_newline_counts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, "a\nb", capsys) == "2 lines, 0 blank\n"


def test_whitespace_only_line_is_blank(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(tmp_path, "a\n  \t\n", capsys) == "2 lines, 1 blank\n"


@pytest.mark.parametrize("with_separator", [False, True])
def test_hyphen_name_is_a_file_not_an_option(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    with_separator: bool,
) -> None:
    (tmp_path / "-n.txt").write_text("a\n\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    argv = ["--", "-n.txt"] if with_separator else ["-n.txt"]
    assert main(argv) == 0
    assert capsys.readouterr().out == "2 lines, 1 blank\n"


def test_unreadable_file_reports_and_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "nope.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (f"lines: can't read {missing}: No such file or directory\n")


def test_non_utf8_file_reports_and_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "latin.txt"
    path.write_bytes(b"caf\xe9\n")
    assert main([str(path)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(f"lines: can't read {path}: ")
    assert captured.err.count("\n") == 1


def test_form_feed_inside_a_line_is_not_a_line_break(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, "a\x0cb\n", capsys) == "1 lines, 0 blank\n"


def test_runs_as_a_module(tmp_path: Path) -> None:
    path = tmp_path / "f.txt"
    path.write_text("a\n\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.lines", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert result.stdout == "2 lines, 1 blank\n"
