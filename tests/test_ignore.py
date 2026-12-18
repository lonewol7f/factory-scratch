from pathlib import Path

import pytest

from wordtally.cli import main

TEXT = "The cat sat. The cat ran!"


def _files(tmp_path: Path, ignore: str, text: str = TEXT) -> tuple[str, str]:
    text_path = tmp_path / "note.txt"
    text_path.write_text(text, encoding="utf-8")
    ignore_path = tmp_path / "ignore.txt"
    ignore_path.write_text(ignore, encoding="utf-8")
    return str(text_path), str(ignore_path)


def test_ignore_leaves_listed_words_out(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text, ignore = _files(tmp_path, "the\n")
    assert main(["--ignore", ignore, text]) == 0
    assert capsys.readouterr().out == "4 words, 3 distinct\n"


def test_ignore_matches_whatever_the_case(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text, ignore = _files(tmp_path, "THE\n")
    assert main(["--ignore", ignore, text]) == 0
    assert capsys.readouterr().out == "4 words, 3 distinct\n"


def test_ignore_skips_comments_blank_lines_and_surrounding_whitespace(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text, ignore = _files(tmp_path, "# a comment\n#cat\n\n  the  \n")
    assert main(["--ignore", ignore, "--top", "1", text]) == 0
    assert capsys.readouterr().out == "4 words, 3 distinct\n2 cat\n"


def test_ignore_lists_one_word_per_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text, ignore = _files(tmp_path, "the\ncat\n")
    assert main(["--ignore", ignore, "--top", "4", text]) == 0
    assert capsys.readouterr().out == "2 words, 2 distinct\n1 ran\n1 sat\n"


def test_missing_ignore_file_is_a_read_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text, _ = _files(tmp_path, "")
    missing = str(tmp_path / "nope.txt")
    assert main(["--ignore", missing, text]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"wordtally: can't read {missing}: No such file or directory\n"


def test_ignore_file_that_is_not_utf8_is_a_read_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text, ignore = _files(tmp_path, "")
    Path(ignore).write_bytes(b"caf\xe9\n")
    assert main(["--ignore", ignore, text]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"wordtally: can't read {ignore}: not valid UTF-8\n"


@pytest.mark.parametrize("with_ignore", [False, True])
def test_text_file_that_is_not_utf8_is_a_read_error(
    with_ignore: bool, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text, ignore = _files(tmp_path, "the\n")
    Path(text).write_bytes(b"caf\xe9\n")
    argv = ["--ignore", ignore, text] if with_ignore else [text]
    assert main(argv) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"wordtally: can't read {text}: not valid UTF-8\n"


def test_missing_text_file_is_still_a_read_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = str(tmp_path / "nope.txt")
    assert main([missing]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"wordtally: can't read {missing}: No such file or directory\n"
