import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.letters import main


def test_lists_the_most_common_letters(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Banana bread!", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "a 4\nb 2\nn 2\nd 1\ne 1\n"


def test_counts_upper_and_lower_case_together_and_only_a_to_z(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Aa 1 a! é ß", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "a 3\n"


def test_lists_five_letters_at_most_with_ties_alphabetical(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("fedcba", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "a 1\nb 1\nc 1\nd 1\ne 1\n"


def test_a_file_with_few_letters_lists_only_those(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("zzy", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "z 2\ny 1\n"


def test_a_file_without_letters_prints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == ""


def test_a_missing_file_is_reported_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "nope.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"letters: can't read {missing}: No such file or directory\n"


def test_runs_as_a_module(tmp_path: Path) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Banana bread!", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.letters", str(text)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert result.stdout == "a 4\nb 2\nn 2\nd 1\ne 1\n"


def test_top_lists_that_many_letters(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Banana bread!", encoding="utf-8")
    assert main(["--top", "2", str(text)]) == 0
    assert capsys.readouterr().out == "a 4\nb 2\n"


def test_top_larger_than_the_letters_lists_them_all(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Banana bread!", encoding="utf-8")
    assert main(["--top", "50", str(text)]) == 0
    assert capsys.readouterr().out == "a 4\nb 2\nn 2\nd 1\ne 1\nr 1\n"


@pytest.mark.parametrize("value", ["0", "-1"])
def test_top_below_one_is_refused_with_exit_2(
    value: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Banana bread!", encoding="utf-8")
    with pytest.raises(SystemExit) as exit_info:
        main(["--top", value, str(text)])
    assert exit_info.value.code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err != ""


def test_top_runs_as_a_module(tmp_path: Path) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Banana bread!", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.letters", "--top", "2", str(text)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert result.stdout == "a 4\nb 2\n"


def test_a_non_utf8_file_is_reported_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    bad = tmp_path / "bad.txt"
    bad.write_bytes(b"ab\xff\xfecd\n")
    assert main([str(bad)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(f"letters: can't read {bad}: ")
    assert len(captured.err.splitlines()) == 1
    assert len(captured.err.strip()) > len(f"letters: can't read {bad}: ")


def test_a_non_utf8_file_as_a_module_has_no_traceback(tmp_path: Path) -> None:
    bad = tmp_path / "bad.txt"
    bad.write_bytes(b"ab\xff\xfecd\n")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.letters", str(bad)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.startswith(f"letters: can't read {bad}: ")
    assert len(result.stderr.splitlines()) == 1


def test_a_directory_is_reported_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main([str(tmp_path)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(f"letters: can't read {tmp_path}: ")


def test_status_documents_top_and_how_to_run() -> None:
    status = (Path(__file__).parent.parent / "docs" / "STATUS.md").read_text(encoding="utf-8")
    letters_row = next(line for line in status.splitlines() if "`wordtally.letters`" in line)
    assert "--top <n>" in letters_row
    assert "five" in letters_row
    assert "python -m wordtally.<module> <file>" in status


def test_top_zero_as_a_module_exits_2(tmp_path: Path) -> None:
    text = tmp_path / "note.txt"
    text.write_text("Banana bread!", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.letters", "--top", "0", str(text)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
    assert result.stdout == ""
    assert result.stderr != ""
