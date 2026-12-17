from pathlib import Path

import pytest

from wordtally.longest import main


def test_count_lists_the_longest_words_alphabetically_within_a_length(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("a bb ccc dd eee", encoding="utf-8")
    assert main(["--count", "2", str(text)]) == 0
    assert capsys.readouterr().out == "3 ccc\n3 eee\n"


def test_without_count_lists_five_words_and_each_word_once(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("aaaaaaa aaaaaaa bbbbbb ccccc dddd eee ff g", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "7 aaaaaaa\n6 bbbbbb\n5 ccccc\n4 dddd\n3 eee\n"


def test_a_word_is_measured_without_its_apostrophes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("don't it's", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "4 don't\n3 it's\n"


def test_a_file_that_is_not_utf8_is_reported_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_bytes(b"\xff\xfe\x00bad")
    assert main([str(text)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"longest: {text} is not UTF-8 text\n"


def test_count_zero_is_a_usage_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "note.txt"
    text.write_text("a bb", encoding="utf-8")
    with pytest.raises(SystemExit) as exit_info:
        main(["--count", "0", str(text)])
    assert exit_info.value.code == 2
    assert "must be at least 1" in capsys.readouterr().err
