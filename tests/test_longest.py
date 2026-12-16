from pathlib import Path

import pytest

from wordtally.longest import main


def _run(tmp_path: Path, text: str) -> tuple[int, str]:
    path = tmp_path / "note.txt"
    path.write_text(text, encoding="utf-8")
    return main([str(path)]), path.name


def test_prints_the_longest_word_and_its_length(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _ = _run(tmp_path, "one three seven two")
    assert code == 0
    assert capsys.readouterr().out == "three 5\n"


@pytest.mark.parametrize("text", ["", "?! ..."])
def test_a_file_without_words_prints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], text: str
) -> None:
    code, _ = _run(tmp_path, text)
    assert code == 0
    assert capsys.readouterr().out == ""


def test_the_first_of_the_longest_words_wins(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _run(tmp_path, "tiny apple grape")
    assert capsys.readouterr().out == "apple 5\n"


def test_words_follow_the_glossary(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _run(tmp_path, "Don't, STOP!")
    assert capsys.readouterr().out == "don't 5\n"


def test_an_unreadable_file_reports_on_stderr_and_returns_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (f"longest: can't read {missing}: No such file or directory\n")
