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


def test_a_file_that_is_not_utf8_is_reported_and_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "latin.txt"
    text.write_bytes(b"caf\xe9")
    assert main([str(text)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"wordtally: {text} is not UTF-8 text\n"


def test_a_file_starting_with_a_byte_order_mark_counts_the_same(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "marked.txt"
    text.write_bytes(b"\xef\xbb\xbf" + b"The cat sat. The cat ran!")
    assert main(["--top", "1", str(text)]) == 0
    assert capsys.readouterr().out == "6 words, 4 distinct\n2 cat\n"


def test_stopwords_leave_out_listed_words_ignoring_case_blanks_and_comments(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("The cat sat. The cat ran!", encoding="utf-8")
    stop = tmp_path / "stop.txt"
    stop.write_text("# a comment\nTHE\n\n", encoding="utf-8")
    assert main(["--stopwords", str(stop), str(text)]) == 0
    assert capsys.readouterr().out == "4 words, 3 distinct\n"


def test_stopwords_apply_to_json_counts_and_top_list(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("The cat sat. The cat ran!", encoding="utf-8")
    stop = tmp_path / "stop.txt"
    stop.write_text("cat\n", encoding="utf-8")
    assert main(["--stopwords", str(stop), "--json", "--top", "1", str(text)]) == 0
    assert capsys.readouterr().out == '{"words": 4, "distinct": 3, "top": [["the", 2]]}\n'


def test_json_without_top_has_only_words_and_distinct(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("The cat sat. The cat ran!", encoding="utf-8")
    assert main(["--json", str(text)]) == 0
    assert capsys.readouterr().out == '{"words": 6, "distinct": 4}\n'


def test_json_honours_min_length(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "note.txt"
    text.write_text(SHORT_WORDS_TEXT, encoding="utf-8")
    assert main(["--json", "--min-length", "4", str(text)]) == 0
    assert capsys.readouterr().out == '{"words": 2, "distinct": 2}\n'


def test_a_missing_stopword_list_is_reported_and_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("The cat", encoding="utf-8")
    stop = tmp_path / "nope.txt"
    assert main(["--stopwords", str(stop), str(text)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (f"wordtally: can't read {stop}: No such file or directory\n")


def test_a_stopword_list_that_is_not_utf8_is_reported_and_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("The cat", encoding="utf-8")
    stop = tmp_path / "stop.txt"
    stop.write_bytes(b"caf\xe9")
    assert main(["--stopwords", str(stop), str(text)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"wordtally: {stop} is not UTF-8 text\n"


def test_json_with_top_prints_one_object(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("The cat sat. The cat ran!", encoding="utf-8")
    assert main(["--json", "--top", "1", str(text)]) == 0
    assert capsys.readouterr().out == '{"words": 6, "distinct": 4, "top": [["cat", 2]]}\n'
