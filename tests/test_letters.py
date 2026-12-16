from pathlib import Path

import pytest

from wordtally.letters import main


def test_lists_the_five_most_common_letters(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Banana bread!", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "a 4\nb 2\nn 2\nd 1\ne 1\n"


def test_case_is_ignored_and_only_a_to_z_count(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Zz Éé 123 !? z K", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "z 3\n"


def test_fewer_than_five_letters_lists_only_those_in_order(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("cab b", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "b 2\na 1\nc 1\n"


@pytest.mark.parametrize("content", ["", "123 !? é"])
def test_a_file_without_letters_prints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], content: str
) -> None:
    text = tmp_path / "note.txt"
    text.write_text(content, encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == ""


def test_a_missing_file_fails_with_a_message_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "nope.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"letters: can't read {missing}: No such file or directory\n"
