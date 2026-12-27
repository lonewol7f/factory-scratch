"""Comparing two texts, as figures and as the wordtally-compare command."""

from pathlib import Path

import pytest

from wordtally.compare import Change, Comparison, Lists, Side, compare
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


def test_show_lists_the_words_that_differ_after_the_six_lines(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    new = _write(tmp_path, "new.txt", NEW_TEXT)
    assert main(["--show", "2", old, new]) == 0
    assert capsys.readouterr().out.splitlines()[6:] == [
        "only in old:",
        "  2 cat",
        "only in new:",
        "  2 dog",
        "  1 a",
        "changed most:",
        "  the 3 -> 2",
    ]


def test_compare_lists_at_most_n_words_with_ties_in_alphabetical_order() -> None:
    old = tally("pear fig pear fig kiwi yew yew elm elm")
    new = tally("plum date plum date lime yew elm")
    assert compare(old, new, show=1).lists == Lists(
        only_in_old=[("fig", 2)],
        only_in_new=[("date", 2)],
        changed_most=[Change("elm", 2, 1)],
    )


def test_compare_puts_the_largest_difference_first_whichever_way_it_went() -> None:
    old = tally("ant bee bee bee cow dot eel eel eel")
    new = tally("ant ant bee cow cow cow dot dot dot dot eel")
    lists = compare(old, new, show=5).lists
    assert lists is not None
    assert lists.changed_most == [
        Change("dot", 1, 4),
        Change("bee", 3, 1),
        Change("cow", 1, 3),
        Change("eel", 3, 1),
        Change("ant", 1, 2),
    ]


def test_a_list_with_nothing_in_it_says_none(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    assert main(["--show", "3", old, old]) == 0
    assert capsys.readouterr().out.splitlines()[6:] == [
        "only in old:",
        "  (none)",
        "only in new:",
        "  (none)",
        "changed most:",
        "  (none)",
    ]


def test_show_below_1_is_a_usage_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    with pytest.raises(SystemExit) as exit_info:
        main(["--show", "0", old, old])
    assert exit_info.value.code == 2
    assert capsys.readouterr().out == ""
