import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.note import main


def _folder(tmp_path: Path) -> Path:
    folder = tmp_path / "notes"
    folder.mkdir()
    return folder


def test_counts_the_words_of_a_note(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    folder = _folder(tmp_path)
    (folder / "cat.txt").write_text("The cat sat. The cat ran!", encoding="utf-8")
    assert main([str(folder), "cat"]) == 0
    assert capsys.readouterr().out == "6 words\n"


@pytest.mark.parametrize("secret_exists", [True, False])
def test_a_name_leading_out_of_the_folder_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], secret_exists: bool
) -> None:
    folder = _folder(tmp_path)
    if secret_exists:
        (tmp_path / "secret.txt").write_text("one two", encoding="utf-8")
    assert main([str(folder), "../secret"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "note: ../secret is outside the folder\n"


def test_a_missing_note_cannot_be_read(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    folder = _folder(tmp_path)
    assert main([str(folder), "dog"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(f"note: can't read {folder / 'dog.txt'}: ")


def test_a_note_linking_to_itself_cannot_be_read(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = _folder(tmp_path)
    (folder / "loop.txt").symlink_to(folder / "loop.txt")
    assert main([str(folder), "loop"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(f"note: can't read {folder / 'loop.txt'}: ")


def test_a_note_linking_to_another_note_in_the_folder_is_counted(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = _folder(tmp_path)
    (folder / "cat.txt").write_text("The cat sat.", encoding="utf-8")
    (folder / "alias.txt").symlink_to(folder / "cat.txt")
    assert main([str(folder), "alias"]) == 0
    assert capsys.readouterr().out == "3 words\n"


def test_runs_as_a_module(tmp_path: Path) -> None:
    folder = _folder(tmp_path)
    (folder / "cat.txt").write_text("The cat sat.", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.note", str(folder), "cat"],
        capture_output=True,
        text=True,
    )
    assert (result.returncode, result.stdout) == (0, "3 words\n")


def test_a_note_linking_out_of_the_folder_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = _folder(tmp_path)
    outside = tmp_path / "outside.txt"
    outside.write_text("one two three", encoding="utf-8")
    (folder / "leak.txt").symlink_to(outside)
    assert main([str(folder), "leak"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "note: leak is outside the folder\n"
