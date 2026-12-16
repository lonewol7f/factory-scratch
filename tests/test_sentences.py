import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.sentences import main


def run(tmp_path: Path, capsys: pytest.CaptureFixture[str], text: str) -> str:
    path = tmp_path / "note.txt"
    path.write_text(text, encoding="utf-8")
    assert main([str(path)]) == 0
    return capsys.readouterr().out


def test_counts_sentences_and_average_words(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run(tmp_path, capsys, "The cat sat.\n\nWhy? It ran home!\n")
    assert out == "3 sentences, 2.3 words on average\n"


def test_a_run_of_end_marks_ends_one_sentence(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tmp_path, capsys, "Really?! Yes... ok") == "3 sentences, 1.0 words on average\n"


def test_text_after_the_last_end_mark_counts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tmp_path, capsys, "One two. Three") == "2 sentences, 1.5 words on average\n"


def test_a_piece_without_a_word_is_no_sentence(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tmp_path, capsys, "Hi. ?? ... \n  ") == "1 sentences, 1.0 words on average\n"


def test_no_words_prints_zeros(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    expected = "0 sentences, 0.0 words on average\n"
    assert run(tmp_path, capsys, "") == expected
    assert run(tmp_path, capsys, "?! ...") == expected


def test_unreadable_path_reports_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(f"sentences: can't read {missing}: ")


def test_runs_as_a_module(tmp_path: Path) -> None:
    path = tmp_path / "note.txt"
    path.write_text("Hello there.", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.sentences", str(path)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout == "1 sentences, 2.0 words on average\n"
