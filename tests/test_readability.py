from pathlib import Path

import pytest

from wordtally.readability import main, reading_ease


def test_reading_ease_scores_a_simple_sentence() -> None:
    assert reading_ease("The cat sat on the mat.") == 116.1


def test_reading_ease_is_none_for_text_with_no_words() -> None:
    assert reading_ease("") is None
    assert reading_ease("... !") is None


def test_main_prints_the_reading_ease(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "in.txt"
    path.write_text("The cat sat on the mat.", encoding="utf-8")
    assert main([str(path)]) == 0
    assert capsys.readouterr().out == "reading ease 116.1\n"


def test_main_prints_na_for_a_file_with_no_words(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "empty.txt"
    path.write_text("", encoding="utf-8")
    assert main([str(path)]) == 0
    assert capsys.readouterr().out == "reading ease n/a\n"


def test_main_reports_a_file_that_is_not_utf8(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "latin.txt"
    path.write_bytes(b"caf\xe9")
    assert main([str(path)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"readability: {path} is not UTF-8 text\n"
