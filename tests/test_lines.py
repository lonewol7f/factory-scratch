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


def test_unreadable_file_reports_on_stderr_and_returns_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"lines: can't read {missing}: No such file or directory\n"


def test_python_m_runs_the_command_and_exits_with_its_status(tmp_path: Path) -> None:
    text = tmp_path / "note.txt"
    text.write_text("one\ntwo", encoding="utf-8")
    ok = subprocess.run(
        [sys.executable, "-m", "wordtally.lines", str(text)], capture_output=True, text=True
    )
    assert (ok.returncode, ok.stdout) == (0, "2 lines, 0 blank\n")
    bad = subprocess.run(
        [sys.executable, "-m", "wordtally.lines", str(tmp_path / "nope")],
        capture_output=True,
        text=True,
    )
    assert bad.returncode == 1


def test_empty_file_is_zero_lines(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "empty.txt"
    text.write_text("", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "0 lines, 0 blank\n"


def test_last_line_without_newline_counts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("one\ntwo", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "2 lines, 0 blank\n"


def test_whitespace_only_line_is_blank(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "note.txt"
    text.write_text("a\n   \n\t\t\nb\n", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "4 lines, 2 blank\n"


def _big(path: Path) -> Path:
    path.write_text("hello world\n" * 100_000, encoding="utf-8")
    return path


def test_large_file_name_with_shell_characters_is_only_a_path(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    big = _big(tmp_path / "big;touch INJECTED")
    assert main([str(big)]) == 0
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("100000 lines, 0 blank\n", "")
    assert not (tmp_path / "INJECTED").exists()


def test_large_file_name_with_space_and_ordinary_name(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    for name in ("big file.txt", "big.txt"):
        assert main([str(_big(tmp_path / name))]) == 0
        captured = capsys.readouterr()
        assert (captured.out, captured.err) == ("100000 lines, 0 blank\n", "")


def test_large_file_starts_no_subprocess_or_shell(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(*args: object, **kwargs: object) -> None:
        raise AssertionError("no subprocess or shell may start")

    monkeypatch.setattr(subprocess, "run", refuse)
    monkeypatch.setattr(subprocess, "Popen", refuse)
    monkeypatch.setattr("os.system", refuse)
    assert main([str(_big(tmp_path / "big.txt"))]) == 0
    assert capsys.readouterr().out == "100000 lines, 0 blank\n"


def test_latin1_file_is_unreadable(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    latin1 = tmp_path / "latin1.txt"
    latin1.write_bytes(b"caf\xe9\n")
    assert main([str(latin1)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    prefix = f"lines: can't read {latin1}: "
    assert captured.err.endswith("\n") and captured.err.count("\n") == 1
    assert captured.err.startswith(prefix) and captured.err[len(prefix) :].strip()


def test_latin1_file_from_command_line_has_no_traceback(tmp_path: Path) -> None:
    latin1 = tmp_path / "latin1.txt"
    latin1.write_bytes(b"caf\xe9\n")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.lines", str(latin1)], capture_output=True, text=True
    )
    assert result.returncode == 1
    assert "Traceback" not in result.stderr
    assert result.stderr.startswith("lines: can't read ")


def test_utf8_non_ascii_file_counts(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = tmp_path / "cafe.txt"
    text.write_text("café\n", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "1 lines, 0 blank\n"
