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


def test_min_length_leaves_short_words_out_of_the_figures_and_lists(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    new = _write(tmp_path, "new.txt", NEW_TEXT)
    assert main(["--min-length", "4", "--show", "2", old, new]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "old: 1 words, 1 distinct",
        "new: 1 words, 1 distinct",
        "shared: 1 distinct",
        "only in old: 0 distinct",
        "only in new: 0 distinct",
        "overlap: 1.000",
        "only in old:",
        "  (none)",
        "only in new:",
        "  (none)",
        "changed most:",
        "  (none)",
    ]


def test_min_length_below_1_is_a_usage_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    with pytest.raises(SystemExit) as exit_info:
        main(["--min-length", "0", old, old])
    assert exit_info.value.code == 2
    assert capsys.readouterr().out == ""


def test_ignore_leaves_listed_words_out_of_the_figures_and_lists(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    new = _write(tmp_path, "new.txt", NEW_TEXT)
    ignore = _write(tmp_path, "ignore.txt", "The\n\n# common words\ndog\n")
    assert main(["--show", "2", "--ignore", ignore, old, new]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "old: 6 words, 5 distinct",
        "new: 5 words, 5 distinct",
        "shared: 4 distinct",
        "only in old: 1 distinct",
        "only in new: 1 distinct",
        "overlap: 0.667",
        "only in old:",
        "  2 cat",
        "only in new:",
        "  1 a",
        "changed most:",
        "  (none)",
    ]


def test_an_ignore_file_that_cannot_be_read_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    there = _write(tmp_path, "there.txt", OLD_TEXT)
    absent = str(tmp_path / "absent.txt")
    assert main(["--ignore", absent, there, there]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"wordtally-compare: can't read {absent}: No such file or directory\n"
    assert captured.out == ""


def test_an_ignore_file_that_is_not_utf_8_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    there = _write(tmp_path, "there.txt", OLD_TEXT)
    latin = tmp_path / "latin.txt"
    latin.write_bytes(b"caf\xe9\n")
    assert main(["--ignore", str(latin), there, there]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"wordtally-compare: {latin} is not UTF-8 text\n"
    assert captured.out == ""


def test_a_word_on_an_ignore_line_that_starts_with_a_hash_is_not_left_out(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    ignore = _write(tmp_path, "ignore.txt", "#cat\n# sat\n")
    assert main(["--ignore", ignore, old, old]) == 0
    assert capsys.readouterr().out.splitlines()[0] == "old: 9 words, 6 distinct"


def test_min_length_and_ignore_together_each_leave_words_out(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    new = _write(tmp_path, "new.txt", NEW_TEXT)
    ignore = _write(tmp_path, "ignore.txt", "sofa\n")
    assert main(["--min-length", "3", "--ignore", ignore, "--show", "5", old, new]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "old: 7 words, 4 distinct",
        "new: 6 words, 4 distinct",
        "shared: 3 distinct",
        "only in old: 1 distinct",
        "only in new: 1 distinct",
        "overlap: 0.600",
        "only in old:",
        "  2 cat",
        "only in new:",
        "  2 dog",
        "changed most:",
        "  the 3 -> 2",
    ]


def test_an_ignore_file_saved_with_a_byte_order_mark_leaves_out_its_first_word(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    ignore = tmp_path / "ignore.txt"
    ignore.write_text("the\n", encoding="utf-8-sig")
    assert main(["--ignore", str(ignore), old, old]) == 0
    assert capsys.readouterr().out.splitlines()[0] == "old: 6 words, 5 distinct"


def test_rate_shows_words_per_1000_and_leaves_the_six_lines_as_they_are(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    new = _write(tmp_path, "new.txt", NEW_TEXT)
    assert main(["--show", "1", old, new]) == 0
    six_lines = capsys.readouterr().out.splitlines()[:6]
    assert main(["--rate", "--show", "1", old, new]) == 0
    assert capsys.readouterr().out.splitlines() == [
        *six_lines,
        "only in old:",
        "  222.2 cat",
        "only in new:",
        "  222.2 dog",
        "changed most:",
        "  the 333.3 -> 222.2",
    ]


def test_rate_does_not_list_a_word_whose_count_differs_but_rate_is_the_same(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", "cat dog")
    new = _write(tmp_path, "new.txt", "cat cat dog dog")
    assert main(["--rate", "--show", "3", old, new]) == 0
    assert capsys.readouterr().out.splitlines()[-2:] == ["changed most:", "  (none)"]


def test_rate_lists_a_word_with_the_same_count_in_a_short_text_and_a_long_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", "cat dog")
    new = _write(tmp_path, "new.txt", "cat ant bee cow")
    assert main(["--rate", "--show", "3", old, new]) == 0
    assert capsys.readouterr().out.splitlines()[-2:] == ["changed most:", "  cat 500.0 -> 250.0"]


def test_compare_orders_by_the_exact_difference_in_rate_with_ties_in_alphabetical_order() -> None:
    # By count ant changed most (4 -> 2); by rate bee did (100 -> 400 per 1,000).
    old = tally("ant ant ant ant bee fig fig fig fig fig")
    new = tally("ant bee bee yak yak")
    lists = compare(old, new, show=5, rate=True).lists
    assert lists is not None
    assert [change.word for change in lists.changed_most] == ["bee", "ant"]
    # ant and bee both differ by exactly 1,000 / 9, which floating point would tell apart.
    old = tally("ant ant bee yew yew yew yew yew yew")
    new = tally("ant ant ant bee bee yew yew yew yew")
    lists = compare(old, new, show=5, rate=True).lists
    assert lists is not None
    assert [change.word for change in lists.changed_most] == ["yew", "ant", "bee"]


def test_rate_counts_only_the_words_that_ignore_leaves(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    new = _write(tmp_path, "new.txt", NEW_TEXT)
    ignore = _write(tmp_path, "ignore.txt", "the\n")
    assert main(["--rate", "--show", "1", "--ignore", ignore, old, new]) == 0
    assert capsys.readouterr().out.splitlines()[6:] == [
        "only in old:",
        "  333.3 cat",
        "only in new:",
        "  285.7 dog",
        "changed most:",
        "  on 166.7 -> 142.9",
    ]


def test_rate_of_a_text_without_a_word_lists_the_other_texts_words(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    empty = _write(tmp_path, "empty.txt", "")
    words = _write(tmp_path, "words.txt", "cat cat dog")
    for old, new, heading in [(empty, words, "only in new:"), (words, empty, "only in old:")]:
        assert main(["--rate", "--show", "3", old, new]) == 0
        lines = capsys.readouterr().out.splitlines()
        assert lines[lines.index(heading) + 1 :][:2] == ["  666.7 cat", "  333.3 dog"]
        assert lines[-2:] == ["changed most:", "  (none)"]
