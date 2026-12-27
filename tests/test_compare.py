import json
import subprocess
import sysconfig
from pathlib import Path

import pytest

from wordtally.compare.cli import main
from wordtally.compare.comparison import Change, Comparison, Entry, compare
from wordtally.tally import tally

OLD_TEXT = "The cat sat on the sofa. The cat ran."
NEW_TEXT = "The dog sat on the sofa. A dog ran."
SIX_LINES = (
    "old: 9 words, 6 distinct\n"
    "new: 9 words, 7 distinct\n"
    "shared: 5 distinct\n"
    "only in old: 1 distinct\n"
    "only in new: 2 distinct\n"
    "overlap: 0.625\n"
)


def write_texts(folder: Path, old: str, new: str) -> tuple[Path, Path]:
    old_path = folder / "old.txt"
    new_path = folder / "new.txt"
    old_path.write_text(old, encoding="utf-8")
    new_path.write_text(new, encoding="utf-8")
    return old_path, new_path


def test_prints_the_six_figures_of_two_texts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old, new = write_texts(tmp_path, OLD_TEXT, NEW_TEXT)
    assert main([str(old), str(new)]) == 0
    assert capsys.readouterr().out == SIX_LINES


@pytest.mark.parametrize(
    ("text", "overlap"), [(OLD_TEXT, "overlap: 1.000"), ("... !", "overlap: 0.000")]
)
def test_the_overlap_of_a_text_with_itself(
    text: str, overlap: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old, new = write_texts(tmp_path, text, text)
    assert main([str(old), str(new)]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == overlap


@pytest.mark.parametrize("unreadable", ["old.txt", "new.txt"])
def test_a_text_that_cant_be_read_is_an_error(
    unreadable: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old, new = write_texts(tmp_path, OLD_TEXT, NEW_TEXT)
    path = tmp_path / unreadable
    path.unlink()
    assert main([str(old), str(new)]) == 1
    reason = "No such file or directory"
    assert capsys.readouterr() == ("", f"wordtally-compare: can't read {path}: {reason}\n")


@pytest.mark.parametrize("latin_1", ["old.txt", "new.txt"])
def test_a_text_that_is_not_utf_8_is_an_error(
    latin_1: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old, new = write_texts(tmp_path, OLD_TEXT, NEW_TEXT)
    path = tmp_path / latin_1
    path.write_bytes("café".encode("latin-1"))
    assert main([str(old), str(new)]) == 1
    assert capsys.readouterr() == ("", f"wordtally-compare: {path} is not UTF-8 text\n")


def test_the_installed_command_prints_the_six_figures(tmp_path: Path) -> None:
    write_texts(tmp_path, OLD_TEXT, NEW_TEXT)
    command = Path(sysconfig.get_path("scripts")) / "wordtally-compare"
    run = subprocess.run(
        [command, "old.txt", "new.txt"], cwd=tmp_path, capture_output=True, text=True, check=False
    )
    assert (run.returncode, run.stdout, run.stderr) == (0, SIX_LINES, "")


def test_compare_answers_with_the_figures_of_two_tallies() -> None:
    assert compare(tally(OLD_TEXT), tally(NEW_TEXT)) == Comparison(
        old_words=9,
        old_distinct=6,
        new_words=9,
        new_distinct=7,
        shared=5,
        only_in_old=1,
        only_in_new=2,
        overlap=0.625,
    )


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("", "", Comparison(0, 0, 0, 0, 0, 0, 0, 0.0)),
        ("", "a dog", Comparison(0, 0, 2, 2, 0, 0, 2, 0.0)),
        ("the the cat", "", Comparison(3, 2, 0, 0, 0, 2, 0, 0.0)),
    ],
)
def test_compare_answers_for_empty_tallies_and_prints_nothing(
    old: str, new: str, expected: Comparison, capsys: pytest.CaptureFixture[str]
) -> None:
    assert compare(tally(old), tally(new)) == expected
    assert capsys.readouterr() == ("", "")


def run(folder: Path, capsys: pytest.CaptureFixture[str], old: str, new: str, *options: str) -> str:
    """What the command prints for two texts, after checking that it exits with 0."""
    old_path, new_path = write_texts(folder, old, new)
    assert main([*options, str(old_path), str(new_path)]) == 0
    return capsys.readouterr().out


def test_show_lists_the_words_that_changed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tmp_path, capsys, OLD_TEXT, NEW_TEXT, "--show", "2") == SIX_LINES + (
        "only in old:\n  2 cat\nonly in new:\n  2 dog\n  1 a\nchanged most:\n  the 3 -> 2\n"
    )


def test_show_1_lists_one_word_each_ties_in_alphabetical_order(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = "zebra yak " + "tin " * 2 + "pan " * 2
    new = "wolf vole " + "tin " * 3 + "pan " * 3
    assert run(tmp_path, capsys, old, new, "--show", "1").endswith(
        "only in old:\n  1 yak\nonly in new:\n  1 vole\nchanged most:\n  pan 2 -> 3\n"
    )


def test_changed_most_puts_the_largest_difference_first_whichever_way_it_went() -> None:
    old = tally("ant bee " + "cow " * 3 + "elk " * 4)
    new = tally("ant " * 4 + "bee " * 4 + "cow elk " * 1)
    lists = compare(old, new, show=9).lists
    assert lists is not None
    assert lists.changed_most == (
        Change("ant", 1, 4),
        Change("bee", 1, 4),
        Change("elk", 4, 1),
        Change("cow", 3, 1),
    )


def test_a_list_with_nothing_in_it_says_none(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run(tmp_path, capsys, OLD_TEXT, OLD_TEXT, "--show", "3")
    assert out.endswith(
        "overlap: 1.000\nonly in old:\n  (none)\nonly in new:\n  (none)\nchanged most:\n  (none)\n"
    )


def test_show_below_1_is_a_usage_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    old, new = write_texts(tmp_path, OLD_TEXT, NEW_TEXT)
    with pytest.raises(SystemExit) as exit_info:
        main(["--show", "0", str(old), str(new)])
    assert exit_info.value.code == 2
    assert capsys.readouterr().out == ""


def test_rate_shows_occurrences_per_1000_words(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tmp_path, capsys, OLD_TEXT, NEW_TEXT, "--rate", "--show", "1") == SIX_LINES + (
        "only in old:\n"
        "  222.2 cat\n"
        "only in new:\n"
        "  222.2 dog\n"
        "changed most:\n"
        "  the 333.3 -> 222.2\n"
    )


def test_rate_decides_which_shared_words_changed_and_their_order() -> None:
    # Per 1,000 words: ant 250 -> 125, bee 250 -> 250 (1 of 4, then 2 of 8), cow 500 -> 625.
    old, new = tally("ant bee cow cow"), tally("ant " + "bee " * 2 + "cow " * 5)
    lists = compare(old, new, show=9, rate=True).lists
    assert lists is not None
    assert lists.changed_most == (Change("ant", 250.0, 125.0), Change("cow", 500.0, 625.0))


def test_words_whose_rate_changed_by_the_same_amount_come_in_alphabetical_order() -> None:
    # Of 6 words each, ant goes from 1 to 2 and bee from 2 to 3: both rise by 1,000 / 6.
    old = tally("ant bee bee cow cow cow")
    new = tally("ant ant bee bee bee cow")
    lists = compare(old, new, show=9, rate=True).lists
    assert lists is not None
    assert [change.word for change in lists.changed_most] == ["cow", "ant", "bee"]


def test_rates_asked_for_give_every_word_of_an_empty_text_a_rate_of_0() -> None:
    assert compare(tally(""), tally("dog a dog dog"), rate=True).rates == (
        Change("a", 0.0, 250.0),
        Change("dog", 0.0, 750.0),
    )
    assert compare(tally("cat"), tally(""), rate=True).rates == (Change("cat", 1000.0, 0.0),)


def test_min_length_leaves_short_words_out_of_the_figures_and_lists(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run(tmp_path, capsys, OLD_TEXT, NEW_TEXT, "--min-length", "4", "--show", "9")
    assert out == (
        "old: 1 words, 1 distinct\n"
        "new: 1 words, 1 distinct\n"
        "shared: 1 distinct\n"
        "only in old: 0 distinct\n"
        "only in new: 0 distinct\n"
        "overlap: 1.000\n"
        "only in old:\n  (none)\nonly in new:\n  (none)\nchanged most:\n  (none)\n"
    )


def test_min_length_below_1_is_a_usage_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old, new = write_texts(tmp_path, OLD_TEXT, NEW_TEXT)
    with pytest.raises(SystemExit) as exit_info:
        main(["--min-length", "0", str(old), str(new)])
    assert exit_info.value.code == 2
    assert capsys.readouterr().out == ""


def test_ignore_leaves_listed_words_out_of_the_figures_and_lists(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ignore = tmp_path / "ignore.txt"
    ignore.write_text("The\ndog\n\n# sofa\n", encoding="utf-8")
    out = run(tmp_path, capsys, OLD_TEXT, NEW_TEXT, "--ignore", str(ignore), "--show", "9")
    assert out == (
        "old: 6 words, 5 distinct\n"
        "new: 5 words, 5 distinct\n"
        "shared: 4 distinct\n"
        "only in old: 1 distinct\n"
        "only in new: 1 distinct\n"
        "overlap: 0.667\n"
        "only in old:\n  2 cat\nonly in new:\n  1 a\nchanged most:\n  (none)\n"
    )


@pytest.mark.parametrize(
    ("content", "message"),
    [
        (None, "can't read {path}: No such file or directory"),
        ("café".encode("latin-1"), "{path} is not UTF-8 text"),
    ],
)
def test_an_ignore_file_that_cant_be_used_is_an_error(
    content: bytes | None, message: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old, new = write_texts(tmp_path, OLD_TEXT, NEW_TEXT)
    path = tmp_path / "ignore.txt"
    if content is not None:
        path.write_bytes(content)
    assert main(["--ignore", str(path), str(old), str(new)]) == 1
    assert capsys.readouterr() == ("", f"wordtally-compare: {message.format(path=path)}\n")


def run_here(
    folder: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    *options: str,
    status: int = 0,
) -> str:
    """What the command prints for old.txt and new.txt, run in the folder that holds them."""
    write_texts(folder, OLD_TEXT, NEW_TEXT)
    monkeypatch.chdir(folder)
    assert main([*options, "old.txt", "new.txt"]) == status
    return capsys.readouterr().out


JSON_LINE = (
    '{"old": {"path": "old.txt", "words": 9, "distinct": 6}, '
    '"new": {"path": "new.txt", "words": 9, "distinct": 7}, '
    '"shared": 5, "only_in_old": 1, "only_in_new": 2, "overlap": 0.625}\n'
)


def test_json_prints_the_figures_as_one_object_on_one_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    assert run_here(tmp_path, capsys, monkeypatch, "--format", "json") == JSON_LINE


def test_json_with_show_carries_the_three_lists(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    out = run_here(tmp_path, capsys, monkeypatch, "--format", "json", "--show", "2")
    assert out == JSON_LINE.removesuffix("}\n") + (
        ', "lists": {"only_in_old": [{"word": "cat", "count": 2}], '
        '"only_in_new": [{"word": "dog", "count": 2}, {"word": "a", "count": 1}], '
        '"changed_most": [{"word": "the", "old": 3, "new": 2}]}}\n'
    )


def test_json_has_an_empty_array_for_a_list_with_nothing_in_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run(tmp_path, capsys, OLD_TEXT, OLD_TEXT, "--format", "json", "--show", "3")
    assert json.loads(out)["lists"] == {"only_in_old": [], "only_in_new": [], "changed_most": []}


def test_json_writes_characters_outside_ascii_as_they_are(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "café"
    folder.mkdir()
    out = run(folder, capsys, OLD_TEXT, NEW_TEXT, "--format", "json")
    assert "café" in out


def test_json_with_rate_holds_rates_to_one_decimal_place(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run(tmp_path, capsys, OLD_TEXT, NEW_TEXT, "--format", "json", "--rate", "--show", "1")
    answer = json.loads(out)
    assert answer["lists"] == {
        "only_in_old": [{"word": "cat", "count": 222.2}],
        "only_in_new": [{"word": "dog", "count": 222.2}],
        "changed_most": [{"word": "the", "old": 333.3, "new": 222.2}],
    }
    assert (answer["old"]["words"], answer["overlap"]) == (9, 0.625)


CSV_LINES = (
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


@pytest.mark.parametrize("show", [[], ["--show", "1"]])
def test_the_installed_command_prints_every_word_as_csv(show: list[str], tmp_path: Path) -> None:
    write_texts(tmp_path, OLD_TEXT, NEW_TEXT)
    command = Path(sysconfig.get_path("scripts")) / "wordtally-compare"
    run = subprocess.run(
        [command, "--format", "csv", *show, "old.txt", "new.txt"],
        cwd=tmp_path,
        capture_output=True,
        check=False,
    )
    assert (run.returncode, run.stdout.decode(), run.stderr) == (0, CSV_LINES, b"")


def test_csv_with_rate_holds_rates_and_their_difference(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    lines = run(tmp_path, capsys, OLD_TEXT, NEW_TEXT, "--format", "csv", "--rate").splitlines()
    assert {"cat,222.2,0.0,-222.2", "on,111.1,111.1,0.0", "the,333.3,222.2,-111.1"} <= set(lines)


def test_a_change_of_rate_too_small_to_show_has_no_minus_sign(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # cat is 1 of 2,000 words, then 1 of 2,001: its rate falls by 0.00025.
    old, new = "cat" + " dog" * 1999, "cat" + " dog" * 2000
    lines = run(tmp_path, capsys, old, new, "--format", "csv", "--rate").splitlines()
    assert lines[1] == "cat,0.5,0.5,0.0"


def test_csv_leaves_out_the_words_min_length_leaves_out(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run(tmp_path, capsys, OLD_TEXT, NEW_TEXT, "--format", "csv", "--min-length", "4")
    assert out == "word,old,new,change\nsofa,1,1,0\n"


@pytest.mark.parametrize(
    ("form", "expected"),
    [
        ("text", SIX_LINES),
        ("json", JSON_LINE),
        ("csv", CSV_LINES),
    ],
)
def test_out_writes_to_the_file_and_prints_nothing(
    form: str,
    expected: str,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    out = run_here(tmp_path, capsys, monkeypatch, "--format", form, "--out", "result.txt")
    assert out == ""
    assert (tmp_path / "result.txt").read_text(encoding="utf-8") == expected


def test_an_out_file_that_cant_be_written_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old, new = write_texts(tmp_path, OLD_TEXT, NEW_TEXT)
    path = tmp_path / "missing" / "result.txt"
    assert main(["--out", str(path), str(old), str(new)]) == 1
    reason = "No such file or directory"
    assert capsys.readouterr() == ("", f"wordtally-compare: can't write {path}: {reason}\n")


@pytest.mark.parametrize("unusable", ["old.txt", "new.txt", "ignore.txt"])
@pytest.mark.parametrize("content", [None, "café".encode("latin-1")])
def test_out_is_not_written_when_an_input_cant_be_used(
    unusable: str, content: bytes | None, tmp_path: Path
) -> None:
    old, new = write_texts(tmp_path, OLD_TEXT, NEW_TEXT)
    ignore = tmp_path / "ignore.txt"
    ignore.write_text("dog\n", encoding="utf-8")
    if content is None:
        (tmp_path / unusable).unlink()
    else:
        (tmp_path / unusable).write_bytes(content)
    kept, absent = tmp_path / "kept.txt", tmp_path / "absent.txt"
    kept.write_text("as it was\n", encoding="utf-8")
    for out in (kept, absent):
        assert main(["--ignore", str(ignore), "--out", str(out), str(old), str(new)]) == 1
    assert kept.read_text(encoding="utf-8") == "as it was\n"
    assert not absent.exists()


@pytest.mark.parametrize("form", ["text", "json", "csv"])
@pytest.mark.parametrize(("under", "status"), [("0.7", 3), ("0.625", 0), ("0.6", 0)])
def test_fail_under_exits_with_3_when_the_overlap_is_below_it(
    form: str,
    under: str,
    status: int,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    plain = run_here(tmp_path, capsys, monkeypatch, "--format", form)
    options = ("--format", form, "--fail-under", under)
    assert run_here(tmp_path, capsys, monkeypatch, *options, status=status) == plain
    run_here(tmp_path, capsys, monkeypatch, *options, "--out", "result.txt", status=status)
    assert (tmp_path / "result.txt").read_text(encoding="utf-8") == plain


def test_fail_under_compares_the_overlap_as_it_is_reported(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # 2 of 3 words are shared: the overlap is reported as 0.667.
    out = run(tmp_path, capsys, "ant bee", "ant bee cow", "--fail-under", "0.667")
    assert out.endswith("overlap: 0.667\n")


@pytest.mark.parametrize("under", ["1.5", "-0.1", "nan", "half"])
def test_fail_under_outside_0_to_1_is_a_usage_error(
    under: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old, new = write_texts(tmp_path, OLD_TEXT, NEW_TEXT)
    with pytest.raises(SystemExit) as exit_info:
        main(["--fail-under", under, str(old), str(new)])
    assert exit_info.value.code == 2
    assert capsys.readouterr().out == ""


def test_rate_orders_the_words_one_text_has_alone() -> None:
    lists = compare(tally("ant bee bee cow"), tally("cow"), show=9, rate=True).lists
    assert lists is not None
    assert lists.only_in_old == (Entry("bee", 500.0), Entry("ant", 250.0))


def ignoring(folder: Path, content: str, encoding: str = "utf-8") -> tuple[str, str]:
    """The options that leave out the words of an ignore file holding `content`."""
    path = folder / "ignore.txt"
    path.write_text(content, encoding=encoding)
    return "--ignore", str(path)


def test_ignore_leaves_out_the_first_word_of_a_file_with_a_byte_order_mark(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    options = ignoring(tmp_path, "the\nran\n", encoding="utf-8-sig")
    assert run(tmp_path, capsys, OLD_TEXT, NEW_TEXT, *options) == (
        "old: 5 words, 4 distinct\n"
        "new: 6 words, 5 distinct\n"
        "shared: 3 distinct\n"
        "only in old: 1 distinct\n"
        "only in new: 2 distinct\n"
        "overlap: 0.500\n"
    )
    out = run(tmp_path, capsys, OLD_TEXT, NEW_TEXT, *options, "--format", "csv")
    assert not [line for line in out.splitlines() if line.startswith(("the,", "ran,"))]


@pytest.mark.parametrize("listed", ["caf\u00e9", "CAF\u00c9"])
def test_ignore_leaves_out_what_a_listed_accented_word_is_counted_as(
    listed: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    options = ignoring(tmp_path, listed + "\n")
    texts = ("The caf\u00e9 ran.", "A caf\u00e9 sat.")
    assert run(tmp_path, capsys, *texts, *options, "--format", "csv") == (
        "word,old,new,change\na,0,1,1\nran,1,0,-1\nsat,0,1,1\nthe,1,0,-1\n"
    )


def test_ignore_leaves_out_what_a_listed_word_with_a_curly_apostrophe_is_counted_as(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    options = ignoring(tmp_path, "don\u2019t\n")
    texts = ("I don\u2019t run.", "You don\u2019t run.")
    assert run(tmp_path, capsys, *texts, *options, "--format", "csv") == (
        "word,old,new,change\ni,1,0,-1\nrun,1,1,0\nyou,0,1,1\n"
    )


def test_ignore_leaves_out_every_listed_word_of_a_file_with_a_byte_order_mark(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    options = ignoring(tmp_path, "caf\u00e9\ndon\u2019t\n", encoding="utf-8-sig")
    text = "caf\u00e9 don\u2019t go"
    assert run(tmp_path, capsys, text, text, *options, "--show", "9") == (
        "old: 1 words, 1 distinct\n"
        "new: 1 words, 1 distinct\n"
        "shared: 1 distinct\n"
        "only in old: 0 distinct\n"
        "only in new: 0 distinct\n"
        "overlap: 1.000\n"
        "only in old:\n  (none)\nonly in new:\n  (none)\nchanged most:\n  (none)\n"
    )
    out = run(tmp_path, capsys, text, text, *options, "--format", "csv")
    assert out == "word,old,new,change\ngo,1,1,0\n"


@pytest.mark.parametrize(
    ("content", "encoding"), [("# sofa\n", "utf-8-sig"), ("  # sofa\n", "utf-8")]
)
def test_ignore_takes_no_words_from_a_comment_line(
    content: str, encoding: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    options = ignoring(tmp_path, content, encoding=encoding)
    out = run(tmp_path, capsys, OLD_TEXT, NEW_TEXT, *options, "--format", "csv")
    assert "sofa,1,1,0" in out.splitlines()


@pytest.mark.parametrize(
    ("listed", "text", "kept"),
    [("don't", "don't don", "don,1,1,0"), ("The", "the cat", "cat,1,1,0")],
)
def test_ignore_leaves_out_a_listed_word_and_no_other(
    listed: str,
    text: str,
    kept: str,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    options = ignoring(tmp_path, listed + "\n")
    out = run(tmp_path, capsys, text, text, *options, "--format", "csv")
    assert out == f"word,old,new,change\n{kept}\n"
