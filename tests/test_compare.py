"""Comparing two texts, as figures and as the wordtally-compare command."""

from pathlib import Path

import pytest

from wordtally.compare import Comparison, Side, compare
from wordtally.compare.cli import main
from wordtally.tally import tally

OLD_TEXT = "The cat sat on the sofa. The cat ran."
NEW_TEXT = "The dog sat on the sofa. A dog ran."


def _write(folder: Path, name: str, text: str) -> str:
    path = folder / name
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_the_command_prints_six_lines_about_two_texts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    new = _write(tmp_path, "new.txt", NEW_TEXT)
    assert main([old, new]) == 0
    assert capsys.readouterr().out == (
        "old: 9 words, 6 distinct\n"
        "new: 9 words, 7 distinct\n"
        "shared: 5 distinct\n"
        "only in old: 1 distinct\n"
        "only in new: 2 distinct\n"
        "overlap: 0.625\n"
    )


def test_compare_answers_with_the_figures_of_two_tallies() -> None:
    assert compare(tally(OLD_TEXT), tally(NEW_TEXT)) == Comparison(
        old=Side(words=9, distinct=6),
        new=Side(words=9, distinct=7),
        shared=5,
        only_in_old=1,
        only_in_new=2,
        overlap=0.625,
    )


def test_the_overlap_is_1_for_a_text_and_itself_and_0_for_two_without_a_word(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    assert main([old, old]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "overlap: 1.000"
    empty = _write(tmp_path, "empty.txt", "")
    marks = _write(tmp_path, "marks.txt", "... !\n")
    assert main([empty, marks]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "overlap: 0.000"


@pytest.mark.parametrize("missing", ["OLD", "NEW"])
def test_a_text_that_cannot_be_read_is_an_error(
    missing: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    there = _write(tmp_path, "there.txt", OLD_TEXT)
    absent = str(tmp_path / "absent.txt")
    assert main([absent, there] if missing == "OLD" else [there, absent]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"wordtally-compare: can't read {absent}: No such file or directory\n"
    assert captured.out == ""


@pytest.mark.parametrize("bad", ["OLD", "NEW"])
def test_a_text_that_is_not_utf_8_is_an_error(
    bad: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    there = _write(tmp_path, "there.txt", OLD_TEXT)
    latin = tmp_path / "latin.txt"
    latin.write_bytes(b"caf\xe9")
    assert main([str(latin), there] if bad == "OLD" else [there, str(latin)]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"wordtally-compare: {latin} is not UTF-8 text\n"
    assert captured.out == ""
