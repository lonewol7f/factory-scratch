from pathlib import Path

import pytest

from wordtally.lines import main


def _run(tmp_path: Path, content: str, capsys: pytest.CaptureFixture[str]) -> str:
    path = tmp_path / "note.txt"
    path.write_text(content, encoding="utf-8", newline="")
    assert main([str(path)]) == 0
    return capsys.readouterr().out


def test_counts_lines_and_blank_lines(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(tmp_path, "The cat sat.\n\nWhy? It ran home!\n", capsys) == "3 lines, 1 blank\n"


def test_last_line_without_newline_counts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, "one\ntwo", capsys) == "2 lines, 0 blank\n"


def test_whitespace_only_lines_are_blank(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, "a\n   \n\t\nb\n", capsys) == "4 lines, 2 blank\n"


def test_empty_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(tmp_path, "", capsys) == "0 lines, 0 blank\n"


def test_missing_file_exits_1_with_message(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "nope.txt"
    assert main([str(path)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"lines: can't read {path}: No such file or directory\n"
