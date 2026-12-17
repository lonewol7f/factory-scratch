from pathlib import Path

import pytest

from wordtally.compare import main


def test_prints_the_words_only_each_file_has(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    a.write_text("a b c", encoding="utf-8")
    b.write_text("b c d", encoding="utf-8")
    assert main([str(a), str(b)]) == 0
    assert capsys.readouterr().out == f"only in {a}:\na\nonly in {b}:\nd\n"


def test_a_second_file_that_is_not_utf8_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    a.write_text("a b c", encoding="utf-8")
    b.write_bytes(b"\xff\xfe\x00bad")
    assert main([str(a), str(b)]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"compare: {b} is not UTF-8 text\n"
    assert captured.out == ""


def test_headings_show_the_paths_as_given(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "a.txt").write_text("a b", encoding="utf-8")
    (tmp_path / "b.txt").write_text("b c", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert main(["./a.txt", "./b.txt"]) == 0
    assert capsys.readouterr().out == "only in ./a.txt:\na\nonly in ./b.txt:\nc\n"


def test_same_words_print_both_headings_and_no_words(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    a.write_text("a b c", encoding="utf-8")
    b.write_text("c b a", encoding="utf-8")
    assert main([str(a), str(b)]) == 0
    assert capsys.readouterr().out == f"only in {a}:\nonly in {b}:\n"
