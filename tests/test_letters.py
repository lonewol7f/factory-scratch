from pathlib import Path

import pytest

from wordtally.letters import main


def _run(tmp_path: Path, content: str, capsys: pytest.CaptureFixture[str]) -> str:
    path = tmp_path / "note.txt"
    path.write_text(content, encoding="utf-8")
    assert main([str(path)]) == 0
    return capsys.readouterr().out


def test_lists_five_most_common_letters_ties_alphabetical(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, "Banana bread!", capsys) == "a 4\nb 2\nn 2\nd 1\ne 1\n"


def test_case_is_ignored_and_output_is_lowercase(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, "aAA Bb", capsys) == "a 3\nb 2\n"


def test_only_letters_a_to_z_are_counted(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, "a1 2,3.\t\nécole ß", capsys) == "a 1\nc 1\ne 1\nl 1\no 1\n"


def test_non_ascii_letters_that_lowercase_to_ascii_are_not_counted(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, "Kİ", capsys) == ""


def test_fewer_than_five_letters(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(tmp_path, "zzy", capsys) == "z 2\ny 1\n"


def test_empty_file_and_file_without_letters_print_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path, "", capsys) == ""
    assert _run(tmp_path, "123 !?\n", capsys) == ""


def test_missing_file_exits_1_with_message(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "nope.txt"
    assert main([str(path)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"letters: can't read {path}: No such file or directory\n"
