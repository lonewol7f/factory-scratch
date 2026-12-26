from pathlib import Path

import pytest

from wordtally.compare.cli import main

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


def write(path: Path, text: str) -> str:
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_prints_the_six_figures_of_two_texts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = write(tmp_path / "old.txt", OLD_TEXT)
    new = write(tmp_path / "new.txt", NEW_TEXT)
    assert main([old, new]) == 0
    assert capsys.readouterr().out == SIX_LINES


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


def test_show_lists_the_words_that_differ_after_the_six_figures(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = write(tmp_path / "old.txt", OLD_TEXT)
    new = write(tmp_path / "new.txt", NEW_TEXT)
    assert main(["--show", "2", old, new]) == 0
    assert capsys.readouterr().out == SIX_LINES + (
        "only in old:\n  2 cat\nonly in new:\n  2 dog\n  1 a\nchanged most:\n  the 3 -> 2\n"
    )


def test_a_list_with_nothing_in_it_says_none(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = write(tmp_path / "old.txt", OLD_TEXT)
    assert main(["--show", "3", text, text]) == 0
    assert capsys.readouterr().out.endswith(
        "only in old:\n  (none)\nonly in new:\n  (none)\nchanged most:\n  (none)\n"
    )


def test_show_1_lists_at_most_one_word_under_each_heading(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = write(tmp_path / "old.txt", OLD_TEXT)
    new = write(tmp_path / "new.txt", NEW_TEXT)
    assert main(["--show", "1", old, new]) == 0
    assert capsys.readouterr().out == SIX_LINES + (
        "only in old:\n  2 cat\nonly in new:\n  2 dog\nchanged most:\n  the 3 -> 2\n"
    )


@pytest.mark.parametrize("n", ["0", "-3", "two"])
def test_show_needs_a_whole_number_of_at_least_one(
    n: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = write(tmp_path / "old.txt", OLD_TEXT)
    new = write(tmp_path / "new.txt", NEW_TEXT)
    with pytest.raises(SystemExit) as exit_info:
        main(["--show", n, old, new])
    assert exit_info.value.code == 2
    captured = capsys.readouterr()
    assert "usage:" in captured.err
    assert captured.out == ""


def test_rate_shows_occurrences_per_1000_words_in_the_lists(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = write(tmp_path / "old.txt", OLD_TEXT)
    new = write(tmp_path / "new.txt", NEW_TEXT)
    assert main(["--rate", "--show", "1", old, new]) == 0
    assert capsys.readouterr().out == SIX_LINES + (
        "only in old:\n"
        "  222.2 cat\n"
        "only in new:\n"
        "  222.2 dog\n"
        "changed most:\n"
        "  the 333.3 -> 222.2\n"
    )


def test_a_word_with_the_same_count_in_a_longer_text_changed_by_rate(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = write(tmp_path / "old.txt", "cat dog")
    new = write(tmp_path / "new.txt", "cat dog dog dog")
    assert main(["--rate", "--show", "5", old, new]) == 0
    assert capsys.readouterr().out.endswith(
        "changed most:\n  cat 500.0 -> 250.0\n  dog 500.0 -> 750.0\n"
    )


def test_rate_compares_with_a_text_without_a_word(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = write(tmp_path / "old.txt", "")
    new = write(tmp_path / "new.txt", "cat dog")
    assert main(["--rate", "--show", "5", old, new]) == 0
    assert capsys.readouterr().out.endswith(
        "only in old:\n  (none)\nonly in new:\n  500.0 cat\n  500.0 dog\nchanged most:\n  (none)\n"
    )


def test_rate_without_show_prints_the_six_figures_alone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = write(tmp_path / "old.txt", OLD_TEXT)
    new = write(tmp_path / "new.txt", NEW_TEXT)
    assert main(["--rate", old, new]) == 0
    assert capsys.readouterr().out == SIX_LINES


def test_a_rate_is_rounded_from_its_exact_value(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # 7 words in 20,000 are exactly 0.35 per 1,000, which a float holds as slightly less.
    old = write(tmp_path / "old.txt", "cat " * 7 + "dog " * 19_993)
    new = write(tmp_path / "new.txt", "")
    assert main(["--rate", "--show", "2", old, new]) == 0
    assert "only in old:\n  999.6 dog\n  0.4 cat\n" in capsys.readouterr().out


def test_min_length_leaves_short_words_out_of_the_figures_and_the_lists(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = write(tmp_path / "old.txt", OLD_TEXT)
    new = write(tmp_path / "new.txt", NEW_TEXT)
    assert main(["--min-length", "4", "--show", "5", old, new]) == 0
    assert capsys.readouterr().out == (
        "old: 1 words, 1 distinct\n"
        "new: 1 words, 1 distinct\n"
        "shared: 1 distinct\n"
        "only in old: 0 distinct\n"
        "only in new: 0 distinct\n"
        "overlap: 1.000\n"
        "only in old:\n  (none)\n"
        "only in new:\n  (none)\n"
        "changed most:\n  (none)\n"
    )


IGNORE_LIST = "The\ndog\n\n# sofa\n"


def test_ignore_leaves_listed_words_out_of_the_figures_and_the_lists(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = write(tmp_path / "old.txt", OLD_TEXT)
    new = write(tmp_path / "new.txt", NEW_TEXT)
    ignore = write(tmp_path / "ignore.txt", IGNORE_LIST)
    assert main(["--ignore", ignore, "--show", "5", old, new]) == 0
    assert capsys.readouterr().out == (
        "old: 6 words, 5 distinct\n"
        "new: 5 words, 5 distinct\n"
        "shared: 4 distinct\n"
        "only in old: 1 distinct\n"
        "only in new: 1 distinct\n"
        "overlap: 0.667\n"
        "only in old:\n  2 cat\n"
        "only in new:\n  1 a\n"
        "changed most:\n  (none)\n"
    )


def test_an_ignore_list_may_start_with_a_byte_order_mark(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = write(tmp_path / "old.txt", OLD_TEXT)
    new = write(tmp_path / "new.txt", NEW_TEXT)
    ignore = write(tmp_path / "ignore.txt", "\ufeffThe\ndog\n")
    assert main(["--ignore", ignore, old, new]) == 0
    assert capsys.readouterr().out.startswith("old: 6 words, 5 distinct\n")


def test_min_length_and_ignore_leave_out_what_either_leaves_out(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = write(tmp_path / "old.txt", OLD_TEXT)
    new = write(tmp_path / "new.txt", NEW_TEXT)
    ignore = write(tmp_path / "ignore.txt", IGNORE_LIST)
    assert main(["--min-length", "3", "--ignore", ignore, old, new]) == 0
    assert capsys.readouterr().out.startswith(
        "old: 5 words, 4 distinct\nnew: 3 words, 3 distinct\nshared: 3 distinct\n"
    )


def test_rates_are_per_1000_of_the_words_that_are_left(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = write(tmp_path / "old.txt", OLD_TEXT)
    new = write(tmp_path / "new.txt", NEW_TEXT)
    ignore = write(tmp_path / "ignore.txt", IGNORE_LIST)
    assert main(["--ignore", ignore, "--rate", "--show", "1", old, new]) == 0
    assert "only in old:\n  333.3 cat\nonly in new:\n  200.0 a\n" in capsys.readouterr().out


def test_min_length_below_one_is_a_usage_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = write(tmp_path / "old.txt", OLD_TEXT)
    new = write(tmp_path / "new.txt", NEW_TEXT)
    with pytest.raises(SystemExit) as exit_info:
        main(["--min-length", "0", old, new])
    assert exit_info.value.code == 2
    captured = capsys.readouterr()
    assert "usage:" in captured.err
    assert captured.out == ""


def test_an_ignore_list_that_does_not_exist_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = write(tmp_path / "old.txt", OLD_TEXT)
    new = write(tmp_path / "new.txt", NEW_TEXT)
    path = tmp_path / "absent.txt"
    assert main(["--ignore", str(path), old, new]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"wordtally-compare: can't read {path}: No such file or directory\n"
    assert captured.out == ""


def test_an_ignore_list_that_is_not_utf_8_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = write(tmp_path / "old.txt", OLD_TEXT)
    new = write(tmp_path / "new.txt", NEW_TEXT)
    path = tmp_path / "ignore.txt"
    path.write_bytes("café".encode("latin-1"))
    assert main(["--ignore", str(path), old, new]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"wordtally-compare: {path} is not UTF-8 text\n"
    assert captured.out == ""


JSON_FIGURES = (
    '{"old": {"path": "old.txt", "words": 9, "distinct": 6}, '
    '"new": {"path": "new.txt", "words": 9, "distinct": 7}, '
    '"shared": 5, "only_in_old": 1, "only_in_new": 2, "overlap": 0.625'
)


@pytest.fixture
def in_folder_of_texts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    write(tmp_path / "old.txt", OLD_TEXT)
    write(tmp_path / "new.txt", NEW_TEXT)
    monkeypatch.chdir(tmp_path)


@pytest.mark.usefixtures("in_folder_of_texts")
def test_json_is_one_object_on_one_line(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--format", "json", "old.txt", "new.txt"]) == 0
    assert capsys.readouterr().out == JSON_FIGURES + "}\n"


@pytest.mark.usefixtures("in_folder_of_texts")
def test_json_has_the_lists_when_show_is_given(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--format", "json", "--show", "2", "old.txt", "new.txt"]) == 0
    assert capsys.readouterr().out == JSON_FIGURES + (
        ', "lists": {"only_in_old": [{"word": "cat", "count": 2}], '
        '"only_in_new": [{"word": "dog", "count": 2}, {"word": "a", "count": 1}], '
        '"changed_most": [{"word": "the", "old": 3, "new": 2}]}}\n'
    )


@pytest.mark.usefixtures("in_folder_of_texts")
def test_a_json_list_with_nothing_in_it_is_empty(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--format", "json", "--show", "2", "old.txt", "old.txt"]) == 0
    assert capsys.readouterr().out.endswith(
        '"lists": {"only_in_old": [], "only_in_new": [], "changed_most": []}}\n'
    )


@pytest.mark.usefixtures("in_folder_of_texts")
def test_json_has_characters_outside_ascii_as_they_are(capsys: pytest.CaptureFixture[str]) -> None:
    write(Path("brouillon-été.txt"), OLD_TEXT)
    assert main(["--format", "json", "brouillon-été.txt", "new.txt"]) == 0
    assert capsys.readouterr().out.startswith('{"old": {"path": "brouillon-été.txt", ')


@pytest.mark.usefixtures("in_folder_of_texts")
def test_json_lists_hold_rates_with_rate(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--format", "json", "--rate", "--show", "1", "old.txt", "new.txt"]) == 0
    assert capsys.readouterr().out == JSON_FIGURES + (
        ', "lists": {"only_in_old": [{"word": "cat", "count": 222.2}], '
        '"only_in_new": [{"word": "dog", "count": 222.2}], '
        '"changed_most": [{"word": "the", "old": 333.3, "new": 222.2}]}}\n'
    )


CSV_OF_COUNTS = (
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


@pytest.mark.usefixtures("in_folder_of_texts")
@pytest.mark.parametrize("show", [[], ["--show", "1"]])
def test_csv_has_every_word_of_either_text(
    show: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--format", "csv", *show, "old.txt", "new.txt"]) == 0
    assert capsys.readouterr().out == CSV_OF_COUNTS


@pytest.mark.usefixtures("in_folder_of_texts")
def test_csv_holds_rates_and_their_difference_with_rate(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--format", "csv", "--rate", "old.txt", "new.txt"]) == 0
    assert capsys.readouterr().out == (
        "word,old,new,change\n"
        "a,0.0,111.1,111.1\n"
        "cat,222.2,0.0,-222.2\n"
        "dog,0.0,222.2,222.2\n"
        "on,111.1,111.1,0.0\n"
        "ran,111.1,111.1,0.0\n"
        "sat,111.1,111.1,0.0\n"
        "sofa,111.1,111.1,0.0\n"
        "the,333.3,222.2,-111.1\n"
    )


def test_a_csv_change_in_rate_is_rounded_once_from_the_exact_difference(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # 1 in 3 is 333.33 and 1 in 6 is 166.67: 166.67 apart, though 333.3 less 166.7 is 166.6.
    old = write(tmp_path / "old.txt", "cat dog owl")
    new = write(tmp_path / "new.txt", "cat dog dog dog owl owl")
    assert main(["--format", "csv", "--rate", old, new]) == 0
    assert "cat,333.3,166.7,-166.7\n" in capsys.readouterr().out


@pytest.mark.usefixtures("in_folder_of_texts")
def test_format_text_is_the_default(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--format", "text", "old.txt", "new.txt"]) == 0
    assert capsys.readouterr().out == SIX_LINES


@pytest.mark.usefixtures("in_folder_of_texts")
def test_an_unknown_format_is_a_usage_error(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(["--format", "xml", "old.txt", "new.txt"])
    assert exit_info.value.code == 2
    captured = capsys.readouterr()
    assert "usage:" in captured.err
    assert captured.out == ""


@pytest.mark.usefixtures("in_folder_of_texts")
def test_out_writes_the_output_to_a_file_and_prints_nothing(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["--out", "result.txt", "old.txt", "new.txt"]) == 0
    assert Path("result.txt").read_bytes() == SIX_LINES.encode()
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("", "")


@pytest.mark.usefixtures("in_folder_of_texts")
def test_an_out_file_that_cannot_be_written_is_an_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = Path("absent") / "result.txt"
    assert main(["--out", str(path), "old.txt", "new.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"wordtally-compare: can't write {path}: No such file or directory\n"
    assert captured.out == ""


@pytest.mark.usefixtures("in_folder_of_texts")
@pytest.mark.parametrize(("limit", "code"), [("0.7", 3), ("0.625", 0), ("0.6", 0)])
def test_fail_under_makes_the_exit_code_3_for_a_lower_overlap(
    limit: str, code: int, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--fail-under", limit, "old.txt", "new.txt"]) == code
    assert capsys.readouterr().out == SIX_LINES


@pytest.mark.usefixtures("in_folder_of_texts")
@pytest.mark.parametrize("limit", ["1.5", "-0.1", "nan", "half"])
def test_fail_under_outside_0_to_1_is_a_usage_error(
    limit: str, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main([f"--fail-under={limit}", "old.txt", "new.txt"])
    assert exit_info.value.code == 2
    captured = capsys.readouterr()
    assert "usage:" in captured.err
    assert captured.out == ""


@pytest.mark.usefixtures("in_folder_of_texts")
def test_fail_under_compares_with_the_overlap_as_it_is_shown(
    capsys: pytest.CaptureFixture[str],
) -> None:
    write(Path("two.txt"), "cat dog")
    write(Path("three.txt"), "cat dog owl")
    assert main(["--fail-under", "0.667", "two.txt", "three.txt"]) == 0
    assert capsys.readouterr().out.endswith("overlap: 0.667\n")


@pytest.mark.usefixtures("in_folder_of_texts")
def test_out_is_written_when_the_overlap_is_too_low(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--out", "result.txt", "--fail-under", "0.7", "old.txt", "new.txt"]) == 3
    assert Path("result.txt").read_text(encoding="utf-8") == SIX_LINES
    assert capsys.readouterr().out == ""


@pytest.mark.usefixtures("in_folder_of_texts")
def test_out_is_not_written_when_a_text_cannot_be_read() -> None:
    assert main(["--out", "result.txt", "old.txt", "absent.txt"]) == 1
    assert not Path("result.txt").exists()
    write(Path("result.txt"), "from an earlier run")
    assert main(["--out", "result.txt", "old.txt", "absent.txt"]) == 1
    assert Path("result.txt").read_text(encoding="utf-8") == "from an earlier run"


@pytest.mark.usefixtures("in_folder_of_texts")
def test_an_out_file_that_cannot_be_written_comes_before_a_low_overlap() -> None:
    assert main(["--out", "absent/result.txt", "--fail-under", "0.7", "old.txt", "new.txt"]) == 1
