import io
import json
import sys
from pathlib import Path

import pytest

from wordtally.cli import main


def test_counts_words_and_distinct_words(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("The cat sat. The cat ran!", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "6 words, 4 distinct\n"


def test_top_lists_the_most_common_words_after_the_summary(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("The cat sat. The cat ran!", encoding="utf-8")
    assert main(["--top", "2", str(text)]) == 0
    assert capsys.readouterr().out == "6 words, 4 distinct\n2 cat\n2 the\n"


def test_top_breaks_ties_alphabetically(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "note.txt"
    text.write_text("The cat sat. The cat ran!", encoding="utf-8")
    assert main(["--top", "4", str(text)]) == 0
    assert capsys.readouterr().out == "6 words, 4 distinct\n2 cat\n2 the\n1 ran\n1 sat\n"


def test_top_larger_than_the_distinct_words_lists_every_word_once(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("The cat sat. The cat ran!", encoding="utf-8")
    assert main(["--top", "10", str(text)]) == 0
    assert capsys.readouterr().out == "6 words, 4 distinct\n2 cat\n2 the\n1 ran\n1 sat\n"


@pytest.mark.parametrize("n", ["0", "-3"])
def test_top_below_one_is_a_usage_error(
    n: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("The cat sat. The cat ran!", encoding="utf-8")
    with pytest.raises(SystemExit) as exit_info:
        main(["--top", n, str(text)])
    assert exit_info.value.code == 2
    captured = capsys.readouterr()
    assert "usage:" in captured.err
    assert captured.out == ""


def test_a_missing_file_is_an_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([str(tmp_path / "absent.txt")]) == 1
    assert "can't read" in capsys.readouterr().err


SHORT_WORDS_TEXT = "The cat sat on the sofa. The cat ran home!"


def test_min_length_leaves_out_short_words_from_the_summary(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text(SHORT_WORDS_TEXT, encoding="utf-8")
    assert main(["--min-length", "4", str(text)]) == 0
    assert capsys.readouterr().out == "2 words, 2 distinct\n"


def test_min_length_applies_to_the_top_list(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text(SHORT_WORDS_TEXT, encoding="utf-8")
    assert main(["--min-length", "4", "--top", "1", str(text)]) == 0
    assert capsys.readouterr().out == "2 words, 2 distinct\n1 home\n"


def test_min_length_longer_than_every_word_leaves_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text(SHORT_WORDS_TEXT, encoding="utf-8")
    assert main(["--min-length", "20", "--top", "3", str(text)]) == 0
    assert capsys.readouterr().out == "0 words, 0 distinct\n"


@pytest.mark.parametrize("n", ["0", "-3"])
def test_min_length_below_one_is_a_usage_error(
    n: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text(SHORT_WORDS_TEXT, encoding="utf-8")
    with pytest.raises(SystemExit) as exit_info:
        main(["--min-length", n, str(text)])
    assert exit_info.value.code == 2
    captured = capsys.readouterr()
    assert "usage:" in captured.err
    assert "must be at least 1" in captured.err
    assert captured.out == ""


A_TEXT = "The cat sat. The cat ran!"
B_TEXT = "The dog ran."


@pytest.fixture
def two_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """a.txt and b.txt in the current folder, so that they print under those names."""
    monkeypatch.chdir(tmp_path)
    Path("a.txt").write_text(A_TEXT, encoding="utf-8")
    Path("b.txt").write_text(B_TEXT, encoding="utf-8")


@pytest.mark.usefixtures("two_files")
def test_several_paths_print_a_line_each_and_then_a_total(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["a.txt", "b.txt"]) == 0
    assert capsys.readouterr().out == (
        "a.txt: 6 words, 4 distinct\nb.txt: 3 words, 3 distinct\ntotal: 9 words, 5 distinct\n"
    )
    assert main(["b.txt", "a.txt"]) == 0
    assert capsys.readouterr().out == (
        "b.txt: 3 words, 3 distinct\na.txt: 6 words, 4 distinct\ntotal: 9 words, 5 distinct\n"
    )


@pytest.mark.usefixtures("two_files")
def test_a_path_given_twice_is_counted_twice(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["a.txt", "a.txt"]) == 0
    assert capsys.readouterr().out == (
        "a.txt: 6 words, 4 distinct\na.txt: 6 words, 4 distinct\ntotal: 12 words, 4 distinct\n"
    )


@pytest.mark.usefixtures("two_files")
def test_a_word_in_both_files_is_one_distinct_word_of_the_total(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Path("c.txt").write_text("cat", encoding="utf-8")
    assert main(["c.txt", "c.txt"]) == 0
    assert capsys.readouterr().out.endswith("\ntotal: 2 words, 1 distinct\n")


@pytest.mark.usefixtures("two_files")
def test_a_line_starts_with_the_path_as_it_was_given(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["./a.txt", "b.txt"]) == 0
    assert capsys.readouterr().out == (
        "./a.txt: 6 words, 4 distinct\nb.txt: 3 words, 3 distinct\ntotal: 9 words, 5 distinct\n"
    )


@pytest.mark.usefixtures("two_files")
def test_top_lists_the_words_of_all_paths_together_after_the_total(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["--top", "2", "a.txt", "b.txt"]) == 0
    assert capsys.readouterr().out == (
        "a.txt: 6 words, 4 distinct\nb.txt: 3 words, 3 distinct\ntotal: 9 words, 5 distinct\n"
        "3 the\n2 cat\n"
    )


def test_min_length_applies_to_every_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    Path("a.txt").write_text(SHORT_WORDS_TEXT, encoding="utf-8")
    Path("b.txt").write_text("The dog ran home.", encoding="utf-8")
    assert main(["--min-length", "4", "--top", "1", "a.txt", "b.txt"]) == 0
    assert capsys.readouterr().out == (
        "a.txt: 2 words, 2 distinct\nb.txt: 1 words, 1 distinct\ntotal: 3 words, 2 distinct\n"
        "2 home\n"
    )


@pytest.mark.usefixtures("two_files")
def test_an_unreadable_path_is_reported_and_the_others_are_still_counted(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["a.txt", "absent.txt", "b.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.out == (
        "a.txt: 6 words, 4 distinct\nb.txt: 3 words, 3 distinct\ntotal: 9 words, 5 distinct\n"
    )
    assert captured.err == "wordtally: can't read absent.txt: No such file or directory\n"


@pytest.mark.usefixtures("two_files")
def test_one_readable_path_of_two_keeps_its_line_and_the_total(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["absent.txt", "b.txt"]) == 1
    assert capsys.readouterr().out == "b.txt: 3 words, 3 distinct\ntotal: 3 words, 3 distinct\n"


def test_no_readable_path_of_two_prints_an_empty_total(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["one.txt", "two.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.out == "total: 0 words, 0 distinct\n"
    assert captured.err == (
        "wordtally: can't read one.txt: No such file or directory\n"
        "wordtally: can't read two.txt: No such file or directory\n"
    )


def test_one_unreadable_path_prints_nothing_on_standard_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    absent = tmp_path / "absent.txt"
    assert main(["--top", "2", str(absent)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"wordtally: can't read {absent}: No such file or directory\n"


def stdin_holding(text: str, encoding: str = "utf-8") -> io.TextIOWrapper:
    """A standard input of the UTF-8 bytes of `text`, opened as `encoding`."""
    return io.TextIOWrapper(io.BytesIO(text.encode("utf-8")), encoding=encoding)


def test_a_dash_reads_standard_input_and_prints_what_a_file_would(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", stdin_holding(A_TEXT))
    assert main(["--top", "2", "-"]) == 0
    assert capsys.readouterr().out == "6 words, 4 distinct\n2 cat\n2 the\n"


@pytest.mark.usefixtures("two_files")
def test_a_dash_beside_a_file_has_its_own_line_in_the_order_given(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", stdin_holding(B_TEXT))
    assert main(["-", "a.txt"]) == 0
    assert capsys.readouterr().out == (
        "-: 3 words, 3 distinct\na.txt: 6 words, 4 distinct\ntotal: 9 words, 5 distinct\n"
    )


def test_standard_input_is_read_as_utf8_whatever_the_stream_was_opened_with(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", stdin_holding("caf\u00e9 cat \u2014 cat", "ascii"))
    assert main(["-"]) == 0
    assert capsys.readouterr().out == "3 words, 2 distinct\n"


@pytest.mark.parametrize("options", [[], ["--json"]])
def test_a_dash_given_twice_is_a_usage_error(
    options: list[str], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", stdin_holding(A_TEXT))
    with pytest.raises(SystemExit) as exit_info:
        main([*options, "-", "-"])
    assert exit_info.value.code == 2
    captured = capsys.readouterr()
    assert "`-` can be given only once" in captured.err
    assert captured.out == ""


class UnreadableStream(io.BytesIO):
    """A byte stream whose every read raises an OSError with no error number."""

    def read(self, size: int | None = -1) -> bytes:
        raise OSError("the pipe broke")


@pytest.mark.usefixtures("two_files")
def test_standard_input_that_cannot_be_read_is_reported_and_files_are_still_counted(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(UnreadableStream(), encoding="utf-8"))
    assert main(["-", "a.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.out == "a.txt: 6 words, 4 distinct\ntotal: 6 words, 4 distinct\n"
    assert captured.err == "wordtally: can't read -: the pipe broke\n"


def test_a_closed_standard_input_is_reported(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", None)
    assert main(["-"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "wordtally: can't read -: standard input is closed\n"


@pytest.mark.usefixtures("two_files")
def test_json_prints_the_files_and_the_total_on_one_line(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["--json", "a.txt", "b.txt"]) == 0
    assert capsys.readouterr().out == (
        '{"files": [{"path": "a.txt", "words": 6, "distinct": 4}, '
        '{"path": "b.txt", "words": 3, "distinct": 3}], '
        '"total": {"words": 9, "distinct": 5}}\n'
    )


@pytest.mark.usefixtures("two_files")
def test_json_with_top_lists_the_most_common_words_last(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["--json", "--top", "2", "a.txt", "b.txt"]) == 0
    assert capsys.readouterr().out == (
        '{"files": [{"path": "a.txt", "words": 6, "distinct": 4}, '
        '{"path": "b.txt", "words": 3, "distinct": 3}], '
        '"total": {"words": 9, "distinct": 5}, '
        '"top": [{"word": "the", "count": 3}, {"word": "cat", "count": 2}]}\n'
    )


@pytest.mark.parametrize("path", ["note.txt", "-"])
def test_json_with_one_path_has_the_same_shape(
    path: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    Path("note.txt").write_text(A_TEXT, encoding="utf-8")
    monkeypatch.setattr(sys, "stdin", stdin_holding(A_TEXT))
    assert main(["--json", path]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "files": [{"path": path, "words": 6, "distinct": 4}],
        "total": {"words": 6, "distinct": 4},
    }


def test_json_leaves_short_words_out_of_the_files_the_total_and_the_top(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    Path("a.txt").write_text(SHORT_WORDS_TEXT, encoding="utf-8")
    Path("b.txt").write_text("The dog ran home.", encoding="utf-8")
    assert main(["--json", "--min-length", "4", "--top", "5", "a.txt", "b.txt"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "files": [
            {"path": "a.txt", "words": 2, "distinct": 2},
            {"path": "b.txt", "words": 1, "distinct": 1},
        ],
        "total": {"words": 3, "distinct": 2},
        "top": [{"word": "home", "count": 2}, {"word": "sofa", "count": 1}],
    }


@pytest.mark.usefixtures("two_files")
def test_json_leaves_an_unreadable_path_out(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--json", "absent.txt", "b.txt"]) == 1
    captured = capsys.readouterr()
    assert json.loads(captured.out) == {
        "files": [{"path": "b.txt", "words": 3, "distinct": 3}],
        "total": {"words": 3, "distinct": 3},
    }
    assert captured.err == "wordtally: can't read absent.txt: No such file or directory\n"


def test_json_with_a_single_unreadable_path_has_no_files_and_a_zero_total(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["--json", "absent.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.out == '{"files": [], "total": {"words": 0, "distinct": 0}}\n'
    assert captured.err == "wordtally: can't read absent.txt: No such file or directory\n"


def test_json_writes_characters_outside_ascii_as_they_are(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    Path("caf\u00e9.txt").write_text(A_TEXT, encoding="utf-8")
    assert main(["--json", "caf\u00e9.txt"]) == 0
    assert '"path": "caf\u00e9.txt"' in capsys.readouterr().out


@pytest.mark.usefixtures("two_files")
def test_an_option_between_two_paths_prints_what_it_would_before_them(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["a.txt", "--top", "2", "b.txt"]) == 0
    assert capsys.readouterr().out == (
        "a.txt: 6 words, 4 distinct\nb.txt: 3 words, 3 distinct\ntotal: 9 words, 5 distinct\n"
        "3 the\n2 cat\n"
    )


def test_min_length_after_a_path_applies_to_that_path_too(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    Path("a.txt").write_text(SHORT_WORDS_TEXT, encoding="utf-8")
    Path("b.txt").write_text("The dog ran home.", encoding="utf-8")
    assert main(["a.txt", "--min-length", "4", "b.txt"]) == 0
    assert capsys.readouterr().out == (
        "a.txt: 2 words, 2 distinct\nb.txt: 1 words, 1 distinct\ntotal: 3 words, 2 distinct\n"
    )


@pytest.mark.usefixtures("two_files")
def test_json_between_two_paths_prints_what_it_would_before_them(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["--json", "a.txt", "b.txt"]) == 0
    before = capsys.readouterr().out
    assert main(["a.txt", "--json", "b.txt"]) == 0
    assert capsys.readouterr().out == before


@pytest.mark.usefixtures("two_files")
def test_a_dash_after_an_option_reads_standard_input(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", stdin_holding(B_TEXT))
    assert main(["a.txt", "--json", "-"]) == 0
    assert json.loads(capsys.readouterr().out)["files"] == [
        {"path": "a.txt", "words": 6, "distinct": 4},
        {"path": "-", "words": 3, "distinct": 3},
    ]


@pytest.mark.usefixtures("two_files")
def test_options_between_three_paths_apply_to_all_of_them(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Path("c.txt").write_text("cat", encoding="utf-8")
    assert main(["a.txt", "--top", "2", "b.txt", "--json", "c.txt"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert [entry["path"] for entry in result["files"]] == ["a.txt", "b.txt", "c.txt"]
    assert result["top"] == [{"word": "cat", "count": 3}, {"word": "the", "count": 3}]


def test_a_dash_given_twice_around_an_option_is_a_usage_error(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", stdin_holding(A_TEXT))
    with pytest.raises(SystemExit) as exit_info:
        main(["-", "--json", "-"])
    assert exit_info.value.code == 2
    captured = capsys.readouterr()
    assert "`-` can be given only once" in captured.err
    assert captured.out == ""


@pytest.mark.usefixtures("two_files")
def test_an_unknown_option_between_two_paths_is_a_usage_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(["a.txt", "--nope", "b.txt"])
    assert exit_info.value.code == 2
    captured = capsys.readouterr()
    assert "--nope" in captured.err
    assert captured.out == ""


def test_a_path_after_two_dashes_may_start_with_a_dash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    Path("-odd.txt").write_text(A_TEXT, encoding="utf-8")
    assert main(["--", "-odd.txt"]) == 0
    assert capsys.readouterr().out == "6 words, 4 distinct\n"
    Path("b.txt").write_text(B_TEXT, encoding="utf-8")
    assert main(["b.txt", "--top", "2", "--", "-odd.txt"]) == 0
    assert capsys.readouterr().out == (
        "b.txt: 3 words, 3 distinct\n-odd.txt: 6 words, 4 distinct\ntotal: 9 words, 5 distinct\n"
        "3 the\n2 cat\n"
    )


@pytest.mark.usefixtures("two_files")
def test_json_has_each_path_as_it_was_given(capsys: pytest.CaptureFixture[str]) -> None:
    Path("ch").mkdir()
    Path("ch/a.txt").write_text(A_TEXT, encoding="utf-8")
    Path("ch/b.txt").write_text(B_TEXT, encoding="utf-8")
    assert main(["--json", "./ch/a.txt", "ch//b.txt"]) == 0
    files = json.loads(capsys.readouterr().out)["files"]
    assert [entry["path"] for entry in files] == ["./ch/a.txt", "ch//b.txt"]


@pytest.mark.usefixtures("two_files")
def test_json_with_one_path_has_it_as_it_was_given(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--json", "./a.txt"]) == 0
    assert json.loads(capsys.readouterr().out)["files"][0]["path"] == "./a.txt"


@pytest.mark.usefixtures("two_files")
def test_a_file_named_dash_is_told_apart_from_standard_input(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    Path("-").write_text(A_TEXT, encoding="utf-8")
    monkeypatch.setattr(sys, "stdin", stdin_holding(B_TEXT))
    assert main(["--json", "./-", "-"]) == 0
    assert json.loads(capsys.readouterr().out)["files"] == [
        {"path": "./-", "words": 6, "distinct": 4},
        {"path": "-", "words": 3, "distinct": 3},
    ]
    monkeypatch.setattr(sys, "stdin", stdin_holding(B_TEXT))
    assert main(["./-", "-"]) == 0
    assert capsys.readouterr().out == (
        "./-: 6 words, 4 distinct\n-: 3 words, 3 distinct\ntotal: 9 words, 5 distinct\n"
    )


@pytest.mark.usefixtures("two_files")
def test_an_option_between_paths_keeps_each_as_it_was_given(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["./a.txt", "--json", "b.txt"]) == 0
    files = json.loads(capsys.readouterr().out)["files"]
    assert [entry["path"] for entry in files] == ["./a.txt", "b.txt"]


@pytest.mark.usefixtures("two_files")
def test_an_error_names_a_single_path_as_before(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["./absent.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "wordtally: can't read absent.txt: No such file or directory\n"


def test_a_coloured_usage_error_is_the_same_with_and_without_two_dashes(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.delenv("PYTHON_COLORS", raising=False)
    monkeypatch.setenv("FORCE_COLOR", "1")
    errors = []
    for argv in (["--top", "0", "a.txt"], ["--top", "0", "--", "a.txt"]):
        with pytest.raises(SystemExit):
            main(argv)
        errors.append(capsys.readouterr().err)
    assert errors[1] == errors[0]


def test_an_option_left_without_a_value_before_two_dashes_says_so(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(["--top", "--", "a.txt"])
    assert exit_info.value.code == 2
    assert "argument --top: expected one argument" in capsys.readouterr().err
