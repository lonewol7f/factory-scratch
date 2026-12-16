from pathlib import Path

import pytest

from wordtally import lines


def run(tmp_path: Path, text: str, capsys: pytest.CaptureFixture[str]) -> str:
    path = tmp_path / "in.txt"
    path.write_text(text, encoding="utf-8")
    assert lines.main([str(path)]) == 0
    return capsys.readouterr().out


def test_counts_lines_and_blank(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = run(tmp_path, "The cat sat.\n\nWhy? It ran home!\n", capsys)
    assert out == "3 lines, 1 blank\n"


def test_last_line_without_newline_counts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tmp_path, "a\nb", capsys) == "2 lines, 0 blank\n"


def test_whitespace_only_line_is_blank(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(tmp_path, "a\n   \n\t\nb\n", capsys) == "4 lines, 2 blank\n"


def test_form_feed_inside_a_line_does_not_split_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tmp_path, "a\x0cb c\n", capsys) == "1 lines, 0 blank\n"


def test_empty_file_has_no_lines(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(tmp_path, "", capsys) == "0 lines, 0 blank\n"


def test_missing_file_reports_to_stderr(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "missing.txt"
    assert lines.main([str(path)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(f"lines: can't read {path}: ")


def test_status_table_has_a_row_for_lines() -> None:
    status = Path(__file__).parent.parent / "docs" / "STATUS.md"
    rows = [r for r in status.read_text().splitlines() if "wordtally.lines" in r]
    assert len(rows) == 1
    assert rows[0].startswith("|")
    assert "lines, " in rows[0]
