from pathlib import Path

import pytest

from wordtally.sentences import count_sentences, main


def test_count_sentences_counts_each_ended_sentence() -> None:
    assert count_sentences("One. Two! Three?") == 3


def test_count_sentences_counts_grouped_marks_once_and_trailing_text() -> None:
    assert count_sentences("Wait?! What... no") == 3


def test_count_sentences_is_zero_for_empty_text() -> None:
    assert count_sentences("") == 0


def test_count_sentences_ignores_a_mark_inside_a_number() -> None:
    assert count_sentences("It is 3.5 miles.") == 1


def test_count_sentences_ignores_trailing_text_without_a_word() -> None:
    assert count_sentences("One. --") == 1
    assert count_sentences("Hi. _") == 1


def test_main_prints_the_sentence_count(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "in.txt"
    path.write_text("One. Two! Three?", encoding="utf-8")
    assert main([str(path)]) == 0
    assert capsys.readouterr().out == "3 sentences\n"


def test_main_reports_a_file_that_is_not_utf8(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "latin.txt"
    path.write_bytes(b"caf\xe9")
    assert main([str(path)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"sentences: {path} is not UTF-8 text\n"
