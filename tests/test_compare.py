import subprocess
import sysconfig
from pathlib import Path

import pytest

from wordtally.compare.cli import main
from wordtally.compare.comparison import Comparison, compare
from wordtally.tally import tally

OLD_TEXT = "The cat sat on the sofa. The cat ran."
NEW_TEXT = "The dog sat on the sofa. A dog ran."
SIX_LINES = (
    "old: 9 words, 6 distinct\n"
    "new: 9 words, 7 distinct\n"
    "shared: 5 distinct\n"
    "only in old: 1 distinct\n"
    "only in new: 2 distinct\n"
    "overlap: 0.625\n"
)


def write_texts(folder: Path, old: str, new: str) -> tuple[Path, Path]:
    old_path = folder / "old.txt"
    new_path = folder / "new.txt"
    old_path.write_text(old, encoding="utf-8")
    new_path.write_text(new, encoding="utf-8")
    return old_path, new_path


def test_prints_the_six_figures_of_two_texts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old, new = write_texts(tmp_path, OLD_TEXT, NEW_TEXT)
    assert main([str(old), str(new)]) == 0
    assert capsys.readouterr().out == SIX_LINES


@pytest.mark.parametrize(
    ("text", "overlap"), [(OLD_TEXT, "overlap: 1.000"), ("... !", "overlap: 0.000")]
)
def test_the_overlap_of_a_text_with_itself(
    text: str, overlap: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old, new = write_texts(tmp_path, text, text)
    assert main([str(old), str(new)]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == overlap


@pytest.mark.parametrize("unreadable", ["old.txt", "new.txt"])
def test_a_text_that_cant_be_read_is_an_error(
    unreadable: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old, new = write_texts(tmp_path, OLD_TEXT, NEW_TEXT)
    path = tmp_path / unreadable
    path.unlink()
    assert main([str(old), str(new)]) == 1
    reason = "No such file or directory"
    assert capsys.readouterr() == ("", f"wordtally-compare: can't read {path}: {reason}\n")


@pytest.mark.parametrize("latin_1", ["old.txt", "new.txt"])
def test_a_text_that_is_not_utf_8_is_an_error(
    latin_1: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old, new = write_texts(tmp_path, OLD_TEXT, NEW_TEXT)
    path = tmp_path / latin_1
    path.write_bytes("café".encode("latin-1"))
    assert main([str(old), str(new)]) == 1
    assert capsys.readouterr() == ("", f"wordtally-compare: {path} is not UTF-8 text\n")


def test_the_installed_command_prints_the_six_figures(tmp_path: Path) -> None:
    write_texts(tmp_path, OLD_TEXT, NEW_TEXT)
    command = Path(sysconfig.get_path("scripts")) / "wordtally-compare"
    run = subprocess.run(
        [command, "old.txt", "new.txt"], cwd=tmp_path, capture_output=True, text=True, check=False
    )
    assert (run.returncode, run.stdout, run.stderr) == (0, SIX_LINES, "")


def test_compare_answers_with_the_figures_of_two_tallies() -> None:
    assert compare(tally(OLD_TEXT), tally(NEW_TEXT)) == Comparison(
        old_words=9,
        old_distinct=6,
        new_words=9,
        new_distinct=7,
        shared=5,
        only_in_old=1,
        only_in_new=2,
        overlap=0.625,
    )


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("", "", Comparison(0, 0, 0, 0, 0, 0, 0, 0.0)),
        ("", "a dog", Comparison(0, 0, 2, 2, 0, 0, 2, 0.0)),
        ("the the cat", "", Comparison(3, 2, 0, 0, 0, 2, 0, 0.0)),
    ],
)
def test_compare_answers_for_empty_tallies_and_prints_nothing(
    old: str, new: str, expected: Comparison, capsys: pytest.CaptureFixture[str]
) -> None:
    assert compare(tally(old), tally(new)) == expected
    assert capsys.readouterr() == ("", "")
