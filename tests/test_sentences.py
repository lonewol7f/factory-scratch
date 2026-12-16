import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.sentences import main


def _run(tmp_path: Path, content: str, capsys: pytest.CaptureFixture[str]) -> str:
    path = tmp_path / "note.txt"
    path.write_text(content, encoding="utf-8", newline="")
    assert main([str(path)]) == 0
    return capsys.readouterr().out


def test_counts_sentences_and_average_words(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = _run(tmp_path, "The cat sat.\n\nWhy? It ran home!\n", capsys)
    assert out == "3 sentences, 2.3 words on average\n"


def test_run_of_end_marks_ends_one_sentence(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, "What?! Wait... Go", capsys) == "3 sentences, 1.0 words on average\n"


def test_text_after_last_end_mark_counts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, "One two. Three", capsys) == "2 sentences, 1.5 words on average\n"


def test_piece_without_word_is_not_a_sentence(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, "Hi. ?? ... \n  ", capsys) == "1 sentences, 1.0 words on average\n"


@pytest.mark.parametrize("content", ["", "?? ... !\n", "  \n"])
def test_no_sentences(content: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(tmp_path, content, capsys) == "0 sentences, 0.0 words on average\n"


def test_missing_file_exits_1_with_message(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "nope.txt"
    assert main([str(path)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"sentences: can't read {path}: No such file or directory\n"


def test_runs_as_module(tmp_path: Path) -> None:
    path = tmp_path / "note.txt"
    path.write_text("A b. C", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.sentences", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert result.stdout == "2 sentences, 1.5 words on average\n"
