from pathlib import Path

import pytest

from wordtally.paragraphs import count_paragraphs, main


def test_count_paragraphs_treats_a_whitespace_only_line_as_blank() -> None:
    assert count_paragraphs("a\n\nb\n \nc") == 3


def test_count_paragraphs_of_empty_text_is_zero() -> None:
    assert count_paragraphs("") == 0


def test_count_paragraphs_several_blank_lines_separate_only_two() -> None:
    assert count_paragraphs("a\n\n\n\n\nb") == 2


def test_main_prints_the_paragraph_count(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "in.txt"
    path.write_text("a\n\nb", encoding="utf-8")
    assert main([str(path)]) == 0
    assert capsys.readouterr().out == "2 paragraphs\n"


def test_main_reports_a_file_that_is_not_utf8(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "latin.txt"
    path.write_bytes(b"caf\xe9")
    assert main([str(path)]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"paragraphs: {path} is not UTF-8 text\n"
    assert captured.out == ""
