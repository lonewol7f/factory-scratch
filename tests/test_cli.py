import json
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


def _write(tmp_path: Path, name: str, content: str) -> str:
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return str(path)


def test_ignore_leaves_listed_words_out_of_the_summary(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = _write(tmp_path, "note.txt", "The cat sat. The cat ran!")
    ignore = _write(tmp_path, "ignore.txt", "the\n")
    assert main(["--ignore", ignore, text]) == 0
    assert capsys.readouterr().out == "4 words, 3 distinct\n"


def test_ignore_matches_whatever_the_case(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = _write(tmp_path, "note.txt", "The cat sat. The cat ran!")
    ignore = _write(tmp_path, "ignore.txt", "  THE  \n")
    assert main(["--ignore", ignore, text]) == 0
    assert capsys.readouterr().out == "4 words, 3 distinct\n"


def test_ignore_skips_comment_and_blank_lines(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = _write(tmp_path, "note.txt", "The cat sat. The cat ran!")
    ignore = _write(tmp_path, "ignore.txt", "# cat\n\nthe\n")
    assert main(["--ignore", ignore, "--top", "1", text]) == 0
    assert capsys.readouterr().out == "4 words, 3 distinct\n2 cat\n"


def test_ignore_applies_to_the_top_list(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = _write(tmp_path, "note.txt", "The cat sat. The cat ran!")
    ignore = _write(tmp_path, "ignore.txt", "the\n")
    assert main(["--ignore", ignore, "--top", "4", text]) == 0
    assert capsys.readouterr().out == "4 words, 3 distinct\n2 cat\n1 ran\n1 sat\n"


def test_an_unreadable_ignore_file_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = _write(tmp_path, "note.txt", "The cat sat.")
    ignore = tmp_path / "missing.txt"
    assert main(["--ignore", str(ignore), text]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(f"wordtally: can't read {ignore}: ")


def test_json_prints_the_tally_as_one_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = _write(tmp_path, "note.txt", "The cat sat. The cat ran!")
    assert main(["--json", text]) == 0
    out = capsys.readouterr().out
    assert out.count("\n") == 1
    assert json.loads(out) == {"words": 6, "distinct": 4}


def test_json_top_lists_words_in_order_after_the_counts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = _write(tmp_path, "note.txt", "The cat sat. The cat ran!")
    assert main(["--json", "--top", "4", text]) == 0
    out = capsys.readouterr().out
    assert out.count("\n") == 1
    data = json.loads(out)
    assert list(data) == ["words", "distinct", "top"]
    assert data["top"] == [
        {"word": "cat", "count": 2},
        {"word": "the", "count": 2},
        {"word": "ran", "count": 1},
        {"word": "sat", "count": 1},
    ]


def test_json_counts_what_ignore_leaves_in(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = _write(tmp_path, "note.txt", "The cat sat. The cat ran!")
    ignore = _write(tmp_path, "ignore.txt", "the\n")
    assert main(["--json", "--ignore", ignore, "--top", "1", text]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "words": 4,
        "distinct": 3,
        "top": [{"word": "cat", "count": 2}],
    }


def test_json_with_min_length_longer_than_every_word(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = _write(tmp_path, "note.txt", SHORT_WORDS_TEXT)
    assert main(["--json", "--min-length", "20", text]) == 0
    assert json.loads(capsys.readouterr().out) == {"words": 0, "distinct": 0}
    assert main(["--json", "--min-length", "20", "--top", "3", text]) == 0
    assert json.loads(capsys.readouterr().out) == {"words": 0, "distinct": 0, "top": []}
