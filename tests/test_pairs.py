from pathlib import Path

import pytest

from wordtally.pairs import main


def test_count_one_prints_the_most_common_pair(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("the cat the cat sat", encoding="utf-8")
    assert main(["--count", "1", str(text)]) == 0
    assert capsys.readouterr().out == "2 the cat\n"


def test_without_count_ties_are_in_alphabetical_order(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("the cat the cat sat", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "2 the cat\n1 cat sat\n1 cat the\n"


def test_a_pair_does_not_reach_across_a_blank_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("one two\n  \t\nthree four", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "1 one two\n1 three four\n"


def test_a_file_that_is_not_utf8_is_reported_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_bytes(b"\xff\xfe\x00bad")
    assert main([str(text)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"pairs: {text} is not UTF-8 text\n"


def test_count_zero_is_a_usage_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "note.txt"
    text.write_text("a bb", encoding="utf-8")
    with pytest.raises(SystemExit) as exit_info:
        main(["--count", "0", str(text)])
    assert exit_info.value.code == 2
    assert "must be at least 1" in capsys.readouterr().err
