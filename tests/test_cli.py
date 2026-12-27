import errno
import io
import json
import os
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
    """a.txt and b.txt in the current folder."""
    (tmp_path / "a.txt").write_text(A_TEXT, encoding="utf-8")
    (tmp_path / "b.txt").write_text(B_TEXT, encoding="utf-8")
    monkeypatch.chdir(tmp_path)


@pytest.mark.usefixtures("two_files")
@pytest.mark.parametrize(
    ("paths", "lines"),
    [
        (["a.txt", "b.txt"], "a.txt: 6 words, 4 distinct\nb.txt: 3 words, 3 distinct\n"),
        (["b.txt", "a.txt"], "b.txt: 3 words, 3 distinct\na.txt: 6 words, 4 distinct\n"),
    ],
)
def test_several_paths_get_a_line_each_and_a_total(
    paths: list[str], lines: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(paths) == 0
    assert capsys.readouterr().out == lines + "total: 9 words, 5 distinct\n"


@pytest.mark.usefixtures("two_files")
@pytest.mark.parametrize("option", [["--top", "2"], ["--min-length", "2"], ["--json"]])
def test_options_may_stand_between_paths(
    option: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    assert main([*option, "a.txt", "b.txt"]) == 0
    expected = capsys.readouterr().out
    assert main(["a.txt", *option, "b.txt"]) == 0
    assert capsys.readouterr().out == expected


def stdin_holding(monkeypatch: pytest.MonkeyPatch, text: str, encoding: str = "utf-8") -> None:
    """Standard input that holds `text` as UTF-8, in a stream opened with `encoding`."""
    stream = io.TextIOWrapper(io.BytesIO(text.encode("utf-8")), encoding=encoding)
    monkeypatch.setattr(sys, "stdin", stream)


def test_a_dash_reads_standard_input(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    stdin_holding(monkeypatch, A_TEXT)
    assert main(["-"]) == 0
    assert capsys.readouterr().out == "6 words, 4 distinct\n"


def test_standard_input_is_read_as_utf8_whatever_the_stream_says(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    stdin_holding(monkeypatch, "Caf\u00e9 \u2014 cat", encoding="ascii")
    assert main(["-"]) == 0
    assert capsys.readouterr().out == "2 words, 2 distinct\n"


@pytest.mark.parametrize("argv", [["-", "-"], ["-", "--top", "2", "-"], ["--json", "-", "-"]])
def test_a_dash_given_twice_is_a_usage_error(
    argv: list[str], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    stdin_holding(monkeypatch, A_TEXT)
    with pytest.raises(SystemExit) as exit_info:
        main(argv)
    assert exit_info.value.code == 2
    captured = capsys.readouterr()
    assert "`-` can be given only once" in captured.err
    assert captured.out == ""


def cant_read(path: str) -> str:
    return f"wordtally: can't read {path}: No such file or directory\n"


@pytest.mark.usefixtures("two_files")
def test_an_unreadable_path_among_several_leaves_the_others_counted(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["a.txt", "absent.txt", "b.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.out == (
        "a.txt: 6 words, 4 distinct\nb.txt: 3 words, 3 distinct\ntotal: 9 words, 5 distinct\n"
    )
    assert captured.err == cant_read("absent.txt")


@pytest.mark.usefixtures("two_files")
def test_one_readable_path_of_two_keeps_its_line_and_the_total(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["absent.txt", "b.txt"]) == 1
    assert capsys.readouterr().out == "b.txt: 3 words, 3 distinct\ntotal: 3 words, 3 distinct\n"


@pytest.mark.usefixtures("two_files")
def test_when_no_path_can_be_read_the_total_is_zero(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["gone.txt", "absent.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.out == "total: 0 words, 0 distinct\n"
    assert captured.err == cant_read("gone.txt") + cant_read("absent.txt")


@pytest.mark.usefixtures("two_files")
def test_one_unreadable_path_prints_nothing_on_standard_output(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["./absent.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == cant_read("absent.txt")


class BrokenStream(io.RawIOBase):
    def readable(self) -> bool:
        return True

    def readinto(self, buffer: object) -> int:
        raise OSError(errno.EIO, "Input/output error")


@pytest.mark.usefixtures("two_files")
def test_standard_input_that_cant_be_read_is_reported_as_a_dash(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BufferedReader(BrokenStream())))
    assert main(["-", "b.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.out == "b.txt: 3 words, 3 distinct\ntotal: 3 words, 3 distinct\n"
    assert captured.err == "wordtally: can't read -: Input/output error\n"


@pytest.mark.usefixtures("two_files")
def test_closed_standard_input_is_reported_as_a_dash(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", None)
    assert main(["-", "b.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.out == "b.txt: 3 words, 3 distinct\ntotal: 3 words, 3 distinct\n"
    assert captured.err == f"wordtally: can't read -: {os.strerror(errno.EBADF)}\n"


@pytest.mark.usefixtures("two_files")
def test_json_is_one_line_with_the_files_the_total_and_the_top_words(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["--json", "--top", "2", "a.txt", "b.txt"]) == 0
    assert capsys.readouterr().out == (
        '{"files": [{"path": "a.txt", "words": 6, "distinct": 4}, '
        '{"path": "b.txt", "words": 3, "distinct": 3}], '
        '"total": {"words": 9, "distinct": 5}, '
        '"top": [{"word": "the", "count": 3}, {"word": "cat", "count": 2}]}\n'
    )


def test_json_writes_characters_outside_ascii_as_they_are(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "caf\u00e9.txt").write_text(B_TEXT, encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert main(["--json", "caf\u00e9.txt"]) == 0
    assert '"path": "caf\u00e9.txt"' in capsys.readouterr().out


def test_json_with_a_single_unreadable_path_has_no_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["--json", "absent.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.out == '{"files": [], "total": {"words": 0, "distinct": 0}}\n'
    assert captured.err == cant_read("absent.txt")


@pytest.mark.usefixtures("two_files")
def test_a_path_given_twice_is_counted_twice(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["a.txt", "a.txt"]) == 0
    line = "a.txt: 6 words, 4 distinct\n"
    assert capsys.readouterr().out == line + line + "total: 12 words, 4 distinct\n"


@pytest.mark.usefixtures("two_files")
def test_a_path_is_shown_as_it_was_given(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["./a.txt", "b.txt"]) == 0
    assert capsys.readouterr().out.startswith("./a.txt: ")
    assert main(["--json", "./a.txt", "b.txt"]) == 0
    assert '"path": "./a.txt"' in capsys.readouterr().out


@pytest.mark.usefixtures("two_files")
def test_a_dash_beside_a_file_has_its_own_line_and_is_in_the_total(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    stdin_holding(monkeypatch, B_TEXT)
    assert main(["-", "a.txt"]) == 0
    assert capsys.readouterr().out == (
        "-: 3 words, 3 distinct\na.txt: 6 words, 4 distinct\ntotal: 9 words, 5 distinct\n"
    )


@pytest.mark.usefixtures("two_files")
def test_a_file_named_dash_can_be_given_beside_standard_input(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    Path("-").write_text(B_TEXT, encoding="utf-8")
    stdin_holding(monkeypatch, A_TEXT)
    assert main(["./-", "-"]) == 0
    assert capsys.readouterr().out == (
        "./-: 3 words, 3 distinct\n-: 6 words, 4 distinct\ntotal: 9 words, 5 distinct\n"
    )


@pytest.mark.usefixtures("two_files")
def test_top_lists_the_most_common_words_of_all_paths_together(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["--top", "2", "a.txt", "b.txt"]) == 0
    assert capsys.readouterr().out == (
        "a.txt: 6 words, 4 distinct\nb.txt: 3 words, 3 distinct\n"
        "total: 9 words, 5 distinct\n3 the\n2 cat\n"
    )


@pytest.fixture
def short_word_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "sofa.txt").write_text(SHORT_WORDS_TEXT, encoding="utf-8")
    (tmp_path / "dog.txt").write_text("The dog ran home.", encoding="utf-8")
    monkeypatch.chdir(tmp_path)


@pytest.mark.usefixtures("short_word_files")
def test_min_length_applies_to_every_path(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--min-length", "4", "--top", "1", "sofa.txt", "dog.txt"]) == 0
    assert capsys.readouterr().out == (
        "sofa.txt: 2 words, 2 distinct\ndog.txt: 1 words, 1 distinct\n"
        "total: 3 words, 2 distinct\n2 home\n"
    )


@pytest.mark.usefixtures("short_word_files")
def test_min_length_applies_to_the_json(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--json", "--min-length", "4", "--top", "5", "sofa.txt", "dog.txt"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "files": [
            {"path": "sofa.txt", "words": 2, "distinct": 2},
            {"path": "dog.txt", "words": 1, "distinct": 1},
        ],
        "total": {"words": 3, "distinct": 2},
        "top": [{"word": "home", "count": 2}, {"word": "sofa", "count": 1}],
    }


@pytest.mark.usefixtures("two_files")
def test_json_without_top_has_no_top_key(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--json", "a.txt", "b.txt"]) == 0
    out = capsys.readouterr().out
    assert out.count("\n") == 1
    result = json.loads(out)
    assert list(result) == ["files", "total"]
    assert [entry["path"] for entry in result["files"]] == ["a.txt", "b.txt"]


@pytest.mark.parametrize("path", ["a.txt", "-"])
@pytest.mark.usefixtures("two_files")
def test_json_has_the_same_shape_for_one_path(
    path: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    stdin_holding(monkeypatch, A_TEXT)
    assert main(["--json", path]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "files": [{"path": path, "words": 6, "distinct": 4}],
        "total": {"words": 6, "distinct": 4},
    }


@pytest.mark.usefixtures("two_files")
def test_json_leaves_out_an_unreadable_path(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--json", "absent.txt", "b.txt"]) == 1
    captured = capsys.readouterr()
    assert json.loads(captured.out) == {
        "files": [{"path": "b.txt", "words": 3, "distinct": 3}],
        "total": {"words": 3, "distinct": 3},
    }
    assert captured.err == cant_read("absent.txt")


def test_a_path_after_a_double_dash_may_start_with_a_dash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "-note.txt").write_text(B_TEXT, encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert main(["--", "-note.txt"]) == 0
    assert capsys.readouterr().out == "3 words, 3 distinct\n"


def test_no_path_is_a_usage_error(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main([])
    assert exit_info.value.code == 2
    assert "the following arguments are required: path" in capsys.readouterr().err
