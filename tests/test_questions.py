import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.questions import count_questions, main


def test_counts_sentences_that_end_in_a_question_mark() -> None:
    assert count_questions("Why? Because. Really?!") == 2


def test_empty_text_has_no_questions() -> None:
    assert count_questions("") == 0


def test_several_marks_together_end_one_sentence() -> None:
    assert count_questions("What?! Who!? Stop!!! Hm...") == 2


def test_a_mark_not_followed_by_whitespace_does_not_end_a_sentence() -> None:
    assert count_questions("Is v1.2 ok?x Yes!no") == 0


def test_main_prints_the_question_count(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Why? Because. Réally?!", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "2 questions\n"


def test_main_reports_a_file_it_cannot_read(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"questions: can't read {missing}: No such file or directory\n"


def test_main_reports_a_file_that_is_not_utf8(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    bad = tmp_path / "bad.txt"
    bad.write_bytes(b"Why\xff? Yes.")
    assert main([str(bad)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(f"questions: can't read {bad}: ")
    assert "0xff" in captured.err
    assert "Traceback" not in captured.err


def test_module_exits_1_for_a_file_that_is_not_utf8(tmp_path: Path) -> None:
    bad = tmp_path / "bad.txt"
    bad.write_bytes(b"Why\xff? Yes.")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.questions", str(bad)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert result.stdout == ""
    assert "Traceback" not in result.stderr


def test_runs_as_a_module(tmp_path: Path) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Why? Because.", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.questions", str(text)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert result.stdout == "1 questions\n"
