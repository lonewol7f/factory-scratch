from pathlib import Path

import pytest

from wordtally.longest import main


def _write(tmp_path: Path, text: str) -> str:
    path = tmp_path / "note.txt"
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_prints_the_longest_word_and_its_length(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main([_write(tmp_path, "one three seven two")]) == 0
    assert capsys.readouterr().out == "three 5\n"


def test_first_of_equally_long_words_wins(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main([_write(tmp_path, "cat horse mouse dog")]) == 0
    assert capsys.readouterr().out == "horse 5\n"


def test_word_follows_the_glossary_rule(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([_write(tmp_path, "hi, DON'T-stop Ab12CDE!")]) == 0
    assert capsys.readouterr().out == "ab12cde 7\n"


def test_file_without_words_prints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main([_write(tmp_path, "")]) == 0
    assert main([_write(tmp_path, "-- !! ..")]) == 0
    assert capsys.readouterr().out == ""


def test_unreadable_file_reports_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(f"longest: can't read {missing}: ")
