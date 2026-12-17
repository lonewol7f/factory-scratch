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


def test_sentences_and_paragraphs_lines_follow_the_summary_sentences_first(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("One. Two!\n\nThree?", encoding="utf-8")
    assert main(["--paragraphs", "--sentences", str(text)]) == 0
    assert capsys.readouterr().out == "3 words, 3 distinct\n3 sentences\n2 paragraphs\n"


def test_each_flag_alone_adds_only_its_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("One. Two!\n\nThree?", encoding="utf-8")
    assert main(["--sentences", str(text)]) == 0
    assert capsys.readouterr().out == "3 words, 3 distinct\n3 sentences\n"
    assert main(["--paragraphs", str(text)]) == 0
    assert capsys.readouterr().out == "3 words, 3 distinct\n2 paragraphs\n"


def test_sentences_and_paragraphs_come_after_top_and_ignore_min_length(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("The cat sat. The cat ran!\n\nHome.", encoding="utf-8")
    args = ["--top", "1", "--min-length", "4", "--sentences", "--paragraphs", str(text)]
    assert main(args) == 0
    assert capsys.readouterr().out == "1 words, 1 distinct\n1 home\n3 sentences\n2 paragraphs\n"
