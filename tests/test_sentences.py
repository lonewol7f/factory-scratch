from pathlib import Path

import pytest

from wordtally.sentences import main


def run(tmp_path: Path, text: str, capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    path = tmp_path / "in.txt"
    path.write_text(text, encoding="utf-8")
    code = main([str(path)])
    return code, capsys.readouterr().out


def test_counts_sentences_and_average(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run(tmp_path, "The cat sat.\n\nWhy? It ran home!\n", capsys)
    assert code == 0
    assert out == "3 sentences, 2.3 words on average\n"


def test_run_of_end_marks_ends_one_sentence(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, out = run(tmp_path, "Really?! Wait... ok", capsys)
    assert out == "3 sentences, 1.0 words on average\n"


def test_trailing_piece_without_mark_counts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, out = run(tmp_path, "One two. Three four five", capsys)
    assert out == "2 sentences, 2.5 words on average\n"


def test_piece_without_word_is_not_counted(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, out = run(tmp_path, "One two. ... Three four. !? Five six.", capsys)
    assert out == "3 sentences, 2.0 words on average\n"


@pytest.mark.parametrize("text", ["", "...  !?\n"])
def test_no_sentences(tmp_path: Path, capsys: pytest.CaptureFixture[str], text: str) -> None:
    code, out = run(tmp_path, text, capsys)
    assert code == 0
    assert out == "0 sentences, 0.0 words on average\n"


def test_missing_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "nope.txt"
    assert main([str(path)]) == 1
    err = capsys.readouterr().err
    assert err.startswith(f"sentences: can't read {path}: ")
