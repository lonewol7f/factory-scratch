from pathlib import Path

import pytest

from wordtally.sentences import main


def run(tmp_path: Path, capsys: pytest.CaptureFixture[str], text: str) -> tuple[int, str]:
    path = tmp_path / "note.txt"
    path.write_text(text, encoding="utf-8")
    code = main([str(path)])
    return code, capsys.readouterr().out


def test_counts_sentences_and_average_words(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = run(tmp_path, capsys, "The cat sat.\n\nWhy? It ran home!\n")
    assert code == 0
    assert out == "3 sentences, 2.3 words on average\n"


def test_a_run_of_end_marks_closes_one_sentence(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tmp_path, capsys, "Wait... what?!") == (0, "2 sentences, 1.0 words on average\n")


def test_the_end_of_the_text_closes_a_sentence(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tmp_path, capsys, "Hello there world") == (
        0,
        "1 sentences, 3.0 words on average\n",
    )


def test_a_piece_without_a_word_is_no_sentence(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tmp_path, capsys, "?! . Hi.") == (0, "1 sentences, 1.0 words on average\n")


@pytest.mark.parametrize("text", ["", "?! ... !!"])
def test_no_sentences_prints_zeros(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], text: str
) -> None:
    assert run(tmp_path, capsys, text) == (0, "0 sentences, 0.0 words on average\n")


def test_a_missing_file_returns_1_and_reports_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "missing.txt"
    assert main([str(path)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"sentences: can't read {path}: No such file or directory\n"
