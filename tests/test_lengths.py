from pathlib import Path

import pytest

from wordtally.lengths import main


def test_main_draws_a_bar_for_each_word_length(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "in.txt"
    path.write_text("a bb cc ddd", encoding="utf-8")
    assert main([str(path)]) == 0
    assert capsys.readouterr().out == (
        "1 1 ####################\n"
        "2 2 ########################################\n"
        "3 1 ####################\n"
    )


def test_main_gives_a_rare_length_one_hash(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "in.txt"
    path.write_text("a " + "bb " * 99, encoding="utf-8")
    assert main([str(path)]) == 0
    assert capsys.readouterr().out.splitlines()[0] == "1 1 #"


def test_main_reports_a_file_that_is_not_utf8(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "latin.txt"
    path.write_bytes(b"caf\xe9")
    assert main([str(path)]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"lengths: {path} is not UTF-8 text\n"
    assert captured.out == ""
