from pathlib import Path

import pytest

from wordtally.compare.cli import main

OLD_TEXT = "The cat sat on the sofa. The cat ran."
NEW_TEXT = "The dog sat on the sofa. A dog ran."


def write(path: Path, text: str) -> str:
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_prints_the_six_figures_of_two_texts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = write(tmp_path / "old.txt", OLD_TEXT)
    new = write(tmp_path / "new.txt", NEW_TEXT)
    assert main([old, new]) == 0
    assert capsys.readouterr().out == (
        "old: 9 words, 6 distinct\n"
        "new: 9 words, 7 distinct\n"
        "shared: 5 distinct\n"
        "only in old: 1 distinct\n"
        "only in new: 2 distinct\n"
        "overlap: 0.625\n"
    )


def test_two_texts_without_a_word_have_an_overlap_of_zero(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = write(tmp_path / "old.txt", "")
    new = write(tmp_path / "new.txt", "... !\n")
    assert main([old, new]) == 0
    assert capsys.readouterr().out == (
        "old: 0 words, 0 distinct\n"
        "new: 0 words, 0 distinct\n"
        "shared: 0 distinct\n"
        "only in old: 0 distinct\n"
        "only in new: 0 distinct\n"
        "overlap: 0.000\n"
    )


def test_a_text_compared_with_itself_has_an_overlap_of_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = write(tmp_path / "old.txt", OLD_TEXT)
    assert main([text, text]) == 0
    assert capsys.readouterr().out.endswith("overlap: 1.000\n")


@pytest.mark.parametrize("absent", ["old.txt", "new.txt"])
def test_a_text_that_does_not_exist_is_an_error(
    absent: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = write(tmp_path / "old.txt", OLD_TEXT)
    new = write(tmp_path / "new.txt", NEW_TEXT)
    path = tmp_path / absent
    path.unlink()
    assert main([old, new]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"wordtally-compare: can't read {path}: No such file or directory\n"
    assert captured.out == ""


@pytest.mark.parametrize("broken", ["old.txt", "new.txt"])
def test_a_text_that_is_not_utf_8_is_an_error(
    broken: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = write(tmp_path / "old.txt", OLD_TEXT)
    new = write(tmp_path / "new.txt", NEW_TEXT)
    path = tmp_path / broken
    path.write_bytes("Le café".encode("latin-1"))
    assert main([old, new]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"wordtally-compare: {path} is not UTF-8 text\n"
    assert captured.out == ""
