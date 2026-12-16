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


def test_empty_file_has_no_sentences(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(tmp_path, "", capsys) == "0 sentences, 0.0 words on average\n"


def test_unreadable_file_exits_1_with_message_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(f"sentences: can't read {missing}: ")


def test_end_mark_runs_end_one_sentence(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(tmp_path, "Really?! Yes sir... ok", capsys) == "3 sentences, 1.3 words on average\n"


def test_piece_without_a_word_is_no_sentence(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tmp_path, "Hi. ?? ... \n", capsys) == "1 sentences, 1.0 words on average\n"
    assert run(tmp_path, "?? ...", capsys) == "0 sentences, 0.0 words on average\n"


def test_runs_as_a_module(tmp_path: Path) -> None:
    path = tmp_path / "note.txt"
    path.write_text("One two. Three!", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.sentences", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert result.stdout == "2 sentences, 1.5 words on average\n"
