"""Comparing two texts, as figures and as the wordtally-compare command."""

import json
from pathlib import Path

import pytest

from wordtally.compare import Comparison, Lists, Side, WordAmounts, compare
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


def test_format_json_prints_the_figures_as_one_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    _write(tmp_path, "old.txt", OLD_TEXT)
    _write(tmp_path, "new.txt", NEW_TEXT)
    monkeypatch.chdir(tmp_path)
    assert main(["--format", "json", "old.txt", "new.txt"]) == 0
    assert capsys.readouterr().out == (
        '{"old": {"path": "old.txt", "words": 9, "distinct": 6}, '
        '"new": {"path": "new.txt", "words": 9, "distinct": 7}, '
        '"shared": 5, "only_in_old": 1, "only_in_new": 2, "overlap": 0.625}\n'
    )


def test_format_json_with_show_has_the_three_lists(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    new = _write(tmp_path, "new.txt", NEW_TEXT)
    assert main(["--format", "json", "--show", "2", old, new]) == 0
    out = capsys.readouterr().out
    assert out.count("\n") == 1
    assert out.endswith(
        '"overlap": 0.625, "lists": {"only_in_old": [{"word": "cat", "count": 2}], '
        '"only_in_new": [{"word": "dog", "count": 2}, {"word": "a", "count": 1}], '
        '"changed_most": [{"word": "the", "old": 3, "new": 2}]}}\n'
    )
    assert main(["--format", "json", "--show", "2", old, old]) == 0
    assert json.loads(capsys.readouterr().out)["lists"] == {
        "only_in_old": [],
        "only_in_new": [],
        "changed_most": [],
    }
    assert main(["--format", "json", old, new]) == 0
    assert "lists" not in json.loads(capsys.readouterr().out)


def test_format_json_with_rate_has_rates_in_the_lists(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    new = _write(tmp_path, "new.txt", NEW_TEXT)
    assert main(["--format", "json", "--rate", "--show", "1", old, new]) == 0
    assert json.loads(capsys.readouterr().out)["lists"] == {
        "only_in_old": [{"word": "cat", "count": 222.2}],
        "only_in_new": [{"word": "dog", "count": 222.2}],
        "changed_most": [{"word": "the", "old": 333.3, "new": 222.2}],
    }


def test_format_json_keeps_a_path_as_it_was_given(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    _write(tmp_path, "café.txt", OLD_TEXT)
    monkeypatch.chdir(tmp_path)
    assert main(["--format", "json", "./café.txt", "café.txt"]) == 0
    out = capsys.readouterr().out
    assert '"old": {"path": "./café.txt", ' in out
    assert '"new": {"path": "café.txt", ' in out


def test_format_csv_prints_every_word_with_its_counts_and_change(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    new = _write(tmp_path, "new.txt", NEW_TEXT)
    assert main(["--format", "csv", old, new]) == 0
    assert capsys.readouterr().out == (
        "word,old,new,change\n"
        "a,0,1,1\n"
        "cat,2,0,-2\n"
        "dog,0,2,2\n"
        "on,1,1,0\n"
        "ran,1,1,0\n"
        "sat,1,1,0\n"
        "sofa,1,1,0\n"
        "the,3,2,-1\n"
    )


def test_format_csv_with_rate_has_rates_and_their_exact_difference(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    new = _write(tmp_path, "new.txt", NEW_TEXT)
    assert main(["--format", "csv", "--rate", old, new]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[:3] == ["word,old,new,change", "a,0.0,111.1,111.1", "cat,222.2,0.0,-222.2"]
    assert lines[-1] == "the,333.3,222.2,-111.1"
    # The exact difference is 333.33..., though the two rounded rates differ by 333.4.
    old = _write(tmp_path, "old.txt", "cat ant bee")
    new = _write(tmp_path, "new.txt", "cat cat ant")
    assert main(["--format", "csv", "--rate", old, new]) == 0
    assert "cat,333.3,666.7,333.3" in capsys.readouterr().out.splitlines()


def test_format_csv_with_rate_shows_a_fall_that_rounds_to_nothing_as_zero(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # cat falls from 1,000 / 1,000 words to 1,000 / 1,010, which is 0.0099 per 1,000 less.
    old = _write(tmp_path, "old.txt", "cat" + " dog" * 999)
    new = _write(tmp_path, "new.txt", "cat" + " dog" * 1009)
    assert main(["--format", "csv", "--rate", old, new]) == 0
    assert capsys.readouterr().out.splitlines()[1] == "cat,1.0,1.0,0.0"


def test_show_makes_no_difference_to_csv(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    new = _write(tmp_path, "new.txt", NEW_TEXT)
    assert main(["--format", "csv", old, new]) == 0
    without = capsys.readouterr().out
    assert main(["--format", "csv", "--show", "1", old, new]) == 0
    assert capsys.readouterr().out == without


def test_min_length_applies_to_json_and_csv(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    new = _write(tmp_path, "new.txt", NEW_TEXT)
    assert main(["--min-length", "4", "--format", "json", old, new]) == 0
    assert json.loads(capsys.readouterr().out)["old"]["words"] == 1
    assert main(["--min-length", "4", "--format", "csv", old, new]) == 0
    assert capsys.readouterr().out == "word,old,new,change\nsofa,1,1,0\n"


def test_ignore_applies_to_json_and_csv(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    new = _write(tmp_path, "new.txt", NEW_TEXT)
    ignore = _write(tmp_path, "ignore.txt", "the\ndog\n")
    assert main(["--ignore", ignore, "--format", "json", old, new]) == 0
    assert json.loads(capsys.readouterr().out)["old"]["words"] == 6
    assert main(["--ignore", ignore, "--format", "csv", old, new]) == 0
    words = [line.split(",")[0] for line in capsys.readouterr().out.splitlines()[1:]]
    assert words == ["a", "cat", "on", "ran", "sat", "sofa"]


def test_format_text_prints_the_same_as_no_format(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    new = _write(tmp_path, "new.txt", NEW_TEXT)
    assert main(["--show", "2", old, new]) == 0
    without = capsys.readouterr().out
    assert main(["--format", "text", "--show", "2", old, new]) == 0
    assert capsys.readouterr().out == without


def test_compare_answers_with_the_figures_of_two_tallies() -> None:
    assert compare(tally(OLD_TEXT), tally(NEW_TEXT)) == Comparison(
        old=Side(words=9, distinct=6),
        new=Side(words=9, distinct=7),
        shared=5,
        only_in_old=1,
        only_in_new=2,
        overlap=0.625,
        words=[
            WordAmounts("a", 0, 1),
            WordAmounts("cat", 2, 0),
            WordAmounts("dog", 0, 2),
            WordAmounts("on", 1, 1),
            WordAmounts("ran", 1, 1),
            WordAmounts("sat", 1, 1),
            WordAmounts("sofa", 1, 1),
            WordAmounts("the", 3, 2),
        ],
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
        changed_most=[WordAmounts("elm", 2, 1)],
    )


def test_compare_puts_the_largest_difference_first_whichever_way_it_went() -> None:
    old = tally("ant bee bee bee cow dot eel eel eel")
    new = tally("ant ant bee cow cow cow dot dot dot dot eel")
    lists = compare(old, new, show=5).lists
    assert lists is not None
    assert lists.changed_most == [
        WordAmounts("dot", 1, 4),
        WordAmounts("bee", 3, 1),
        WordAmounts("cow", 1, 3),
        WordAmounts("eel", 3, 1),
        WordAmounts("ant", 1, 2),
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


@pytest.mark.parametrize("form", ["text", "json", "csv"])
def test_out_writes_what_would_have_been_printed_to_the_file(
    form: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT + " Café.")
    new = _write(tmp_path, "new.txt", NEW_TEXT)
    args = ["--format", form, "--show", "5", old, new]
    assert main(args) == 0
    printed = capsys.readouterr().out
    result = tmp_path / "result.txt"
    assert main(["--out", str(result), *args]) == 0
    assert capsys.readouterr().out == ""
    assert result.read_text(encoding="utf-8") == printed


def test_an_out_file_that_cannot_be_written_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    result = tmp_path / "absent" / "result.txt"
    assert main(["--out", str(result), old, old]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"wordtally-compare: can't write {result}: No such file or directory\n"
    assert captured.out == ""


@pytest.mark.parametrize("bad", ["a missing text", "a text not in UTF-8", "a missing ignore file"])
def test_an_out_file_is_not_written_when_an_input_cannot_be_used(
    bad: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    there = _write(tmp_path, "there.txt", OLD_TEXT)
    absent = str(tmp_path / "absent.txt")
    latin = tmp_path / "latin.txt"
    latin.write_bytes(b"caf\xe9")
    args = {
        "a missing text": [there, absent],
        "a text not in UTF-8": [there, str(latin)],
        "a missing ignore file": ["--ignore", absent, there, there],
    }[bad]
    kept = Path(_write(tmp_path, "kept.txt", "from before"))
    result = tmp_path / "result.txt"
    for out in (kept, result):
        assert main(["--out", str(out), *args]) == 1
        assert capsys.readouterr().out == ""
    assert kept.read_text(encoding="utf-8") == "from before"
    assert not result.exists()


def test_fail_under_makes_the_exit_code_3_when_the_overlap_is_below_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    new = _write(tmp_path, "new.txt", NEW_TEXT)
    assert main(["--fail-under", "0.7", old, new]) == 3
    below = capsys.readouterr().out
    assert main(["--fail-under", "0.6", old, new]) == 0
    assert capsys.readouterr().out == below
    assert below.endswith("overlap: 0.625\n")
    assert main(["--fail-under", "0.625", old, new]) == 0


def test_fail_under_goes_by_the_overlap_to_three_decimal_places(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", "cat dog")
    new = _write(tmp_path, "new.txt", "cat dog cow")
    assert main(["--fail-under", "0.667", old, new]) == 0
    assert capsys.readouterr().out.endswith("overlap: 0.667\n")


@pytest.mark.parametrize("given", ["--fail-under=1.5", "--fail-under=-0.1", "--fail-under=nan"])
def test_fail_under_outside_0_to_1_is_a_usage_error(
    given: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    with pytest.raises(SystemExit) as exit_info:
        main([given, old, old])
    assert exit_info.value.code == 2
    assert capsys.readouterr().out == ""


def test_fail_under_with_out_writes_the_file_and_an_error_still_exits_with_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = _write(tmp_path, "old.txt", OLD_TEXT)
    new = _write(tmp_path, "new.txt", NEW_TEXT)
    result = tmp_path / "result.txt"
    assert main(["--fail-under", "0.7", "--out", str(result), old, new]) == 3
    assert capsys.readouterr().out == ""
    assert result.read_text(encoding="utf-8").endswith("overlap: 0.625\n")
    unwritable = str(tmp_path / "absent" / "result.txt")
    assert main(["--fail-under", "0.7", "--out", unwritable, old, new]) == 1
