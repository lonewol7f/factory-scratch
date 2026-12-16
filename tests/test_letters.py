from pathlib import Path

import pytest

from wordtally.letters import main


def _run(tmp_path: Path, text: str, capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    path = tmp_path / "note.txt"
    path.write_text(text, encoding="utf-8")
    code = main([str(path)])
    return code, capsys.readouterr().out


def test_lists_the_five_most_common_letters(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = _run(tmp_path, "Banana bread!", capsys)
    assert code == 0
    assert out == "a 4\nb 2\nn 2\nd 1\ne 1\n"


def test_upper_and_lower_case_count_together_and_print_lowercase(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = _run(tmp_path, "AaA b", capsys)
    assert code == 0
    assert out == "a 3\nb 1\n"


def test_fewer_than_five_letters_lists_only_those(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = _run(tmp_path, "abba", capsys)
    assert code == 0
    assert out == "a 2\nb 2\n"


def test_only_a_to_z_count(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = _run(tmp_path, "Cafe 42 é!", capsys)
    assert code == 0
    assert out == "a 1\nc 1\ne 1\nf 1\n"


def test_non_ascii_letters_that_lowercase_to_ascii_are_not_counted(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = _run(tmp_path, "İK", capsys)
    assert code == 0
    assert out == ""


@pytest.mark.parametrize("text", ["", "123 ?!"])
def test_a_file_without_letters_prints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], text: str
) -> None:
    code, out = _run(tmp_path, text, capsys)
    assert code == 0
    assert out == ""


def test_a_missing_file_returns_1_with_a_message_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "missing.txt"
    assert main([str(path)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"letters: can't read {path}: No such file or directory\n"
