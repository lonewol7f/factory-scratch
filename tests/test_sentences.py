from pathlib import Path

import pytest

from wordtally.sentences import main


def _run(tmp_path: Path, text: str, capsys: pytest.CaptureFixture[str]) -> str:
    path = tmp_path / "note.txt"
    path.write_text(text, encoding="utf-8")
    assert main([str(path)]) == 0
    return capsys.readouterr().out


def test_counts_sentences_and_average_words(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = _run(tmp_path, "The cat sat.\n\nWhy? It ran home!\n", capsys)
    assert out == "3 sentences, 2.3 words on average\n"


def test_a_run_of_terminators_ends_one_sentence(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = _run(tmp_path, "Wait?!... Go now", capsys)
    assert out == "2 sentences, 1.5 words on average\n"


def test_trailing_text_with_a_word_counts_but_trailing_marks_do_not(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, "One two. Three", capsys) == "2 sentences, 1.5 words on average\n"
    assert _run(tmp_path, "One two.\n", capsys) == "1 sentences, 2.0 words on average\n"
    assert _run(tmp_path, "One two...", capsys) == "1 sentences, 2.0 words on average\n"


@pytest.mark.parametrize("text", ["", "?!.", "\n"])
def test_no_words_means_no_sentences(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], text: str
) -> None:
    assert _run(tmp_path, text, capsys) == "0 sentences, 0.0 words on average\n"


def test_unreadable_file_reports_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"sentences: can't read {missing}: No such file or directory\n"
