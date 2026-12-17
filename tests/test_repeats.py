from pathlib import Path

import pytest

from wordtally.repeats import main


def test_shows_repeats_with_the_line_of_the_second_word(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("This is is fine.\nThe\nthe end", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "1: is\n3: the\n"


def test_a_repeat_across_an_empty_line_is_not_shown(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("the end\n\nthe start", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == ""


def test_prints_nothing_when_no_word_repeats(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("The cat sat on the mat.", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == ""


def test_only_newlines_end_a_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "note.txt"
    text.write_text("a b\x0cb c\nc\nx is\x0c\nis y", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "1: b\n2: c\n4: is\n"


def test_a_file_that_is_not_utf8_is_reported(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_bytes(b"\xff\xfe\x00bad")
    assert main([str(text)]) == 1
    assert capsys.readouterr().err == f"repeats: {text} is not UTF-8 text\n"


def test_a_blank_line_breaks_a_repeat(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "note.txt"
    text.write_text("the end\n  \nend start", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == ""
