from pathlib import Path

import pytest

from wordtally.letters import main


def test_lists_the_five_most_common_letters_ties_alphabetical(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Banana bread!", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "a 4\nb 2\nn 2\nd 1\ne 1\n"


def test_case_is_ignored_and_other_characters_are_not_counted(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Aa b1 2é!", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "a 2\nb 1\n"


def test_fewer_than_five_letters_lists_only_those(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("zzy", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "z 2\ny 1\n"


@pytest.mark.parametrize("content", ["", "123 !? é"])
def test_file_without_letters_prints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], content: str
) -> None:
    text = tmp_path / "note.txt"
    text.write_text(content, encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == ""


def test_letters_outside_a_to_z_that_lowercase_into_it_are_not_counted(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("İ K", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == ""


def test_unreadable_file_returns_1_with_message_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"letters: can't read {missing}: No such file or directory\n"
