import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.sentences import main


def run(tmp_path: Path, text: str, capsys: pytest.CaptureFixture[str]) -> str:
    path = tmp_path / "note.txt"
    path.write_text(text, encoding="utf-8")
    assert main([str(path)]) == 0
    return capsys.readouterr().out


def test_counts_sentences_and_average_words(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run(tmp_path, "The cat sat.\n\nWhy? It ran home!\n", capsys)
    assert out == "3 sentences, 2.3 words on average\n"


def test_a_run_of_terminators_ends_one_sentence(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tmp_path, "Wait?!...", capsys) == "1 sentences, 1.0 words on average\n"


def test_text_after_the_last_terminator_is_a_sentence(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tmp_path, "One. Two", capsys) == "2 sentences, 1.0 words on average\n"


def test_a_piece_without_a_word_is_no_sentence(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tmp_path, "... ! ?", capsys) == "0 sentences, 0.0 words on average\n"


def test_an_empty_file_has_no_sentences(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(tmp_path, "", capsys) == "0 sentences, 0.0 words on average\n"


def test_a_missing_file_is_reported_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "missing.txt"
    assert main([str(path)]) == 1
    err = capsys.readouterr().err
    assert err.startswith(f"sentences: can't read {path}: ")


def test_runs_as_a_module(tmp_path: Path) -> None:
    path = tmp_path / "note.txt"
    path.write_text("One. Two", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.sentences", str(path)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout == "2 sentences, 1.0 words on average\n"
