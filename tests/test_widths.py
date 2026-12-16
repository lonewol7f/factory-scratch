from pathlib import Path

import pytest

from wordtally.widths import main


def run(tmp_path: Path, content: str, capsys: pytest.CaptureFixture[str]) -> str:
    text = tmp_path / "note.txt"
    text.write_text(content, encoding="utf-8", newline="")
    assert main([str(text)]) == 0
    return capsys.readouterr().out


def test_shows_the_longest_and_average_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tmp_path, "one\nthree\n", capsys) == "longest 5, average 4.0\n"


def test_an_unreadable_file_is_reported_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    assert main([str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"widths: can't read {missing}\n"


def test_blank_lines_count_toward_the_average(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tmp_path, "ab\n\nabcd\n", capsys) == "longest 4, average 2.0\n"


def test_a_last_line_without_a_newline_still_counts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tmp_path, "abc", capsys) == "longest 3, average 3.0\n"


def test_the_average_is_shown_to_one_decimal(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tmp_path, "a\nbb\nbb\n", capsys) == "longest 2, average 1.7\n"


def test_status_document_has_a_row_for_widths() -> None:
    status = Path(__file__).parent.parent / "docs" / "STATUS.md"
    rows = [line for line in status.read_text(encoding="utf-8").splitlines() if "widths" in line]
    assert any("wordtally.widths" in row and "longest" in row for row in rows)


def test_only_a_newline_ends_a_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(tmp_path, "a\fbcd\n", capsys) == "longest 5, average 5.0\n"


def test_an_empty_file_has_no_width(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(tmp_path, "", capsys) == "longest 0, average 0.0\n"
