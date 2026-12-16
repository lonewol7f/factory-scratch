from pathlib import Path

import pytest

from wordtally.lines import main


def test_counts_lines_and_blank_lines(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "note.txt"
    text.write_text("The cat sat.\n\nWhy? It ran home!\n", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "3 lines, 1 blank\n"


def test_a_form_feed_or_unicode_separator_does_not_start_a_new_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("one\x0ctwo" + chr(0x2028) + "three\n", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "1 lines, 0 blank\n"


def test_a_line_of_spaces_or_tabs_is_blank(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("a\n  \n\t\t\n \t \n", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "4 lines, 3 blank\n"


def test_a_last_line_without_a_newline_counts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("one\ntwo", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "2 lines, 0 blank\n"


def test_an_empty_file_has_no_lines(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "empty.txt"
    text.write_text("", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "0 lines, 0 blank\n"


def test_a_missing_file_exits_1_with_a_message_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "nope.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"lines: can't read {missing}: No such file or directory\n"
