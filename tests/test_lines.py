from pathlib import Path

import pytest

from wordtally.lines import main


def test_counts_lines_and_blank_lines(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    note = tmp_path / "note.txt"
    note.write_text("The cat sat.\n\nWhy? It ran home!\n", encoding="utf-8")
    assert main([str(note)]) == 0
    assert capsys.readouterr().out == "3 lines, 1 blank\n"


def test_a_last_line_without_a_newline_counts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    note = tmp_path / "note.txt"
    note.write_text("a\nb", encoding="utf-8")
    assert main([str(note)]) == 0
    assert capsys.readouterr().out == "2 lines, 0 blank\n"


def test_lines_of_only_spaces_or_tabs_are_blank(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    note = tmp_path / "note.txt"
    note.write_text("a\n   \n\t\nb\n", encoding="utf-8")
    assert main([str(note)]) == 0
    assert capsys.readouterr().out == "4 lines, 2 blank\n"


def test_an_empty_file_has_no_lines(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    empty = tmp_path / "empty.txt"
    empty.write_text("", encoding="utf-8")
    assert main([str(empty)]) == 0
    assert capsys.readouterr().out == "0 lines, 0 blank\n"


def test_a_form_feed_or_unicode_separator_does_not_start_a_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    note = tmp_path / "note.txt"
    note.write_text("a\fb c\x1cd\n", encoding="utf-8")
    assert main([str(note)]) == 0
    assert capsys.readouterr().out == "1 lines, 0 blank\n"


def test_a_missing_file_returns_1_with_the_reason_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "nope.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"lines: can't read {missing}: No such file or directory\n"
