import io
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


@pytest.fixture
def chapters(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The current folder, holding the two short files a.txt and b.txt."""
    (tmp_path / "a.txt").write_text("The cat sat. The cat ran!", encoding="utf-8")
    (tmp_path / "b.txt").write_text("The dog ran.", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.mark.usefixtures("chapters")
def test_several_paths_print_a_line_each_and_a_total(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["a.txt", "b.txt"]) == 0
    assert capsys.readouterr().out == (
        "a.txt: 6 words, 4 distinct\nb.txt: 3 words, 3 distinct\ntotal: 9 words, 5 distinct\n"
    )


@pytest.mark.usefixtures("chapters")
def test_a_path_that_cannot_be_read_does_not_stop_the_others(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["a.txt", "absent.txt", "b.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.out == (
        "a.txt: 6 words, 4 distinct\nb.txt: 3 words, 3 distinct\ntotal: 9 words, 5 distinct\n"
    )
    assert captured.err == "wordtally: can't read absent.txt: No such file or directory\n"


@pytest.mark.usefixtures("chapters")
def test_several_paths_with_none_readable_print_an_empty_total(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["absent.txt", "gone.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.out == "total: 0 words, 0 distinct\n"
    assert captured.err == (
        "wordtally: can't read absent.txt: No such file or directory\n"
        "wordtally: can't read gone.txt: No such file or directory\n"
    )


@pytest.mark.usefixtures("chapters")
def test_one_path_that_cannot_be_read_prints_no_count(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["absent.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "wordtally: can't read absent.txt: No such file or directory\n"


def give_standard_input(monkeypatch: pytest.MonkeyPatch, text: str) -> None:
    """Pipe `text` in as UTF-8, on a terminal whose own encoding is another."""
    piped = io.BytesIO(text.encode("utf-8"))
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(piped, encoding="ascii"))


@pytest.mark.usefixtures("chapters")
def test_a_dash_alone_counts_standard_input_as_one_file(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    give_standard_input(monkeypatch, "The cat sat – the cat ran!")
    assert main(["--top", "1", "-"]) == 0
    assert capsys.readouterr().out == "6 words, 4 distinct\n2 cat\n"


@pytest.mark.usefixtures("chapters")
def test_a_second_dash_is_a_usage_error(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    give_standard_input(monkeypatch, "The dog ran.")
    with pytest.raises(SystemExit) as exit_info:
        main(["-", "a.txt", "-"])
    assert exit_info.value.code == 2
    captured = capsys.readouterr()
    assert "- can be given only once" in captured.err
    assert captured.out == ""


@pytest.mark.usefixtures("chapters")
def test_options_may_stand_between_paths(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["a.txt", "--top", "2", "b.txt"]) == 0
    assert capsys.readouterr().out == (
        "a.txt: 6 words, 4 distinct\n"
        "b.txt: 3 words, 3 distinct\n"
        "total: 9 words, 5 distinct\n"
        "3 the\n"
        "2 cat\n"
    )


@pytest.mark.usefixtures("chapters")
def test_standard_input_that_is_closed_cannot_be_read(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", None)
    assert main(["-", "b.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.out == "b.txt: 3 words, 3 distinct\ntotal: 3 words, 3 distinct\n"
    assert captured.err == "wordtally: can't read -: Bad file descriptor\n"


@pytest.mark.usefixtures("chapters")
def test_a_word_in_two_files_is_one_distinct_word_of_the_total(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Path("one.txt").write_text("dog", encoding="utf-8")
    Path("two.txt").write_text("Dog!", encoding="utf-8")
    assert main(["one.txt", "two.txt"]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "total: 2 words, 1 distinct"


@pytest.mark.usefixtures("chapters")
def test_a_path_given_twice_is_counted_twice(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["b.txt", "b.txt"]) == 0
    assert capsys.readouterr().out == (
        "b.txt: 3 words, 3 distinct\nb.txt: 3 words, 3 distinct\ntotal: 6 words, 3 distinct\n"
    )


@pytest.mark.usefixtures("chapters")
def test_a_dash_beside_a_file_has_its_own_line(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    give_standard_input(monkeypatch, "The dog ran.")
    assert main(["a.txt", "-"]) == 0
    assert capsys.readouterr().out == (
        "a.txt: 6 words, 4 distinct\n-: 3 words, 3 distinct\ntotal: 9 words, 5 distinct\n"
    )


@pytest.mark.usefixtures("chapters")
def test_a_file_named_dash_is_read_when_its_folder_is_given(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    give_standard_input(monkeypatch, "The dog ran.")
    Path("./-").write_text("home", encoding="utf-8")
    assert main(["./-"]) == 0
    assert capsys.readouterr().out == "1 words, 1 distinct\n"
    assert main(["-", "./-"]) == 0
    assert capsys.readouterr().out == (
        "-: 3 words, 3 distinct\n-: 1 words, 1 distinct\ntotal: 4 words, 4 distinct\n"
    )


@pytest.mark.usefixtures("chapters")
def test_a_leading_dot_folder_is_not_shown(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["./a.txt", "./absent.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.out == "a.txt: 6 words, 4 distinct\ntotal: 6 words, 4 distinct\n"
    assert captured.err == "wordtally: can't read absent.txt: No such file or directory\n"


@pytest.mark.usefixtures("chapters")
def test_top_ranks_the_words_of_all_paths_together(capsys: pytest.CaptureFixture[str]) -> None:
    Path("c.txt").write_text("sofa sofa the", encoding="utf-8")
    Path("d.txt").write_text("the home the home", encoding="utf-8")
    assert main(["--top", "2", "c.txt", "d.txt"]) == 0
    assert capsys.readouterr().out == (
        "c.txt: 3 words, 2 distinct\n"
        "d.txt: 4 words, 2 distinct\n"
        "total: 7 words, 3 distinct\n"
        "3 the\n"
        "2 home\n"
    )


@pytest.mark.usefixtures("chapters")
def test_min_length_applies_to_every_path(capsys: pytest.CaptureFixture[str]) -> None:
    Path("c.txt").write_text(SHORT_WORDS_TEXT, encoding="utf-8")
    Path("d.txt").write_text("The dog ran home.", encoding="utf-8")
    assert main(["--min-length", "4", "--top", "5", "c.txt", "d.txt"]) == 0
    assert capsys.readouterr().out == (
        "c.txt: 2 words, 2 distinct\n"
        "d.txt: 1 words, 1 distinct\n"
        "total: 3 words, 2 distinct\n"
        "2 home\n"
        "1 sofa\n"
    )


@pytest.mark.usefixtures("chapters")
def test_a_path_after_a_double_dash_may_start_with_a_dash(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Path("-odd.txt").write_text("home", encoding="utf-8")
    assert main(["--", "-odd.txt"]) == 0
    assert capsys.readouterr().out == "1 words, 1 distinct\n"
    assert main(["b.txt", "--top", "1", "--", "-odd.txt", "-absent.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.out == (
        "b.txt: 3 words, 3 distinct\n"
        "-odd.txt: 1 words, 1 distinct\n"
        "total: 4 words, 4 distinct\n"
        "1 dog\n"
    )
    assert captured.err == "wordtally: can't read -absent.txt: No such file or directory\n"


@pytest.mark.usefixtures("chapters")
def test_a_dash_after_a_double_dash_is_still_standard_input(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    give_standard_input(monkeypatch, "The dog ran.")
    assert main(["--", "-"]) == 0
    assert capsys.readouterr().out == "3 words, 3 distinct\n"


@pytest.mark.usefixtures("chapters")
def test_json_prints_each_file_and_the_total_on_one_line(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["--json", "a.txt", "b.txt"]) == 0
    assert capsys.readouterr().out == (
        '{"files": [{"path": "a.txt", "words": 6, "distinct": 4},'
        ' {"path": "b.txt", "words": 3, "distinct": 3}],'
        ' "total": {"words": 9, "distinct": 5}}\n'
    )


@pytest.mark.usefixtures("chapters")
def test_json_with_top_carries_the_most_common_words(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--json", "--top", "2", "a.txt", "b.txt"]) == 0
    assert capsys.readouterr().out == (
        '{"files": [{"path": "a.txt", "words": 6, "distinct": 4},'
        ' {"path": "b.txt", "words": 3, "distinct": 3}],'
        ' "total": {"words": 9, "distinct": 5},'
        ' "top": [{"word": "the", "count": 3}, {"word": "cat", "count": 2}]}\n'
    )


@pytest.mark.usefixtures("chapters")
def test_json_shows_a_path_outside_ascii_as_it_is(capsys: pytest.CaptureFixture[str]) -> None:
    Path("höhle.txt").write_text("The dog ran.", encoding="utf-8")
    assert main(["--json", "höhle.txt"]) == 0
    assert capsys.readouterr().out == (
        '{"files": [{"path": "höhle.txt", "words": 3, "distinct": 3}],'
        ' "total": {"words": 3, "distinct": 3}}\n'
    )


@pytest.mark.usefixtures("chapters")
def test_json_leaves_out_a_path_that_cannot_be_read(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--json", "absent.txt", "b.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.out == (
        '{"files": [{"path": "b.txt", "words": 3, "distinct": 3}],'
        ' "total": {"words": 3, "distinct": 3}}\n'
    )
    assert captured.err == "wordtally: can't read absent.txt: No such file or directory\n"


@pytest.mark.usefixtures("chapters")
def test_json_with_nothing_readable_keeps_its_shape(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--json", "--top", "2", "absent.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.out == '{"files": [], "total": {"words": 0, "distinct": 0}, "top": []}\n'
    assert captured.err == "wordtally: can't read absent.txt: No such file or directory\n"


@pytest.mark.usefixtures("chapters")
def test_json_with_one_path_has_the_shape_of_several(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--json", "a.txt"]) == 0
    assert capsys.readouterr().out == (
        '{"files": [{"path": "a.txt", "words": 6, "distinct": 4}],'
        ' "total": {"words": 6, "distinct": 4}}\n'
    )
