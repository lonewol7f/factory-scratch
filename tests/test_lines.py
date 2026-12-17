import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.lines import main


def test_counts_lines_and_blank_lines(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "note.txt"
    text.write_text("The cat sat.\n\nWhy? It ran home!\n", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "3 lines, 1 blank\n"


def test_unreadable_file_reports_one_line_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"lines: can't read {missing}: No such file or directory\n"


def test_invalid_utf8_reports_the_same_form_of_message(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    bad = tmp_path / "bad.txt"
    bad.write_bytes(b"ok\n\xff\xfe\n")
    assert main([str(bad)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(f"lines: can't read {bad}: ")
    assert captured.err.count("\n") == 1


def test_control_characters_in_the_name_are_escaped(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    name = str(tmp_path / "a\nb\x1b[31mc")
    assert main([name]) == 1
    err = capsys.readouterr().err
    assert err.count("\n") == 1
    assert "\x1b" not in err
    assert "a\\nb\\x1b[31mc" in err


def test_name_beginning_with_a_dash_is_a_file_name(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    Path("-v.txt").write_text("a\nb\n", encoding="utf-8")
    assert main(["-v.txt"]) == 0
    assert capsys.readouterr().out == "2 lines, 0 blank\n"


def test_runs_as_a_module(tmp_path: Path) -> None:
    text = tmp_path / "note.txt"
    text.write_text("a\n\nb\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.lines", str(text)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert (result.returncode, result.stdout) == (0, "3 lines, 1 blank\n")


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        (b"", "0 lines, 0 blank\n"),
        (b"a\nb", "2 lines, 0 blank\n"),
        (b"a\n  \t\nb\n", "3 lines, 1 blank\n"),
        (b"a\r\n\r\nb\r\n", "3 lines, 1 blank\n"),
        (b"a\x0cb\n", "1 lines, 0 blank\n"),
    ],
)
def test_line_edge_cases(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], content: bytes, expected: str
) -> None:
    text = tmp_path / "note.txt"
    text.write_bytes(content)
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == expected
