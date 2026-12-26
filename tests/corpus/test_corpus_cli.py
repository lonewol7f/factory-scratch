import json
import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.corpus.cli import main


def write(folder: Path, texts: dict[str, str]) -> Path:
    """Put each of `texts`, content by name, into `folder`."""
    for name, content in texts.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return folder


def installed(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Run the installed `wordtally-corpus` command in `cwd`."""
    command = Path(sys.executable).parent / "wordtally-corpus"
    return subprocess.run(
        [command, *args], cwd=cwd, capture_output=True, encoding="utf-8", check=False
    )


NOTES = {"a.txt": "cat cat dog", "b.txt": "dog bird"}


def test_the_installed_command_indexes_a_folder(tmp_path: Path) -> None:
    write(tmp_path / "notes", NOTES)
    result = installed(tmp_path, "index", "notes")
    assert result.stdout == "indexed 2 texts: 2 new, 0 changed, 0 removed, 0 unchanged\n"
    assert result.returncode == 0


def test_the_installed_command_lists_the_texts_of_a_folder(tmp_path: Path) -> None:
    write(tmp_path / "notes", NOTES)
    installed(tmp_path, "index", "notes")
    result = installed(tmp_path, "list", "notes")
    assert result.stdout == (
        "name   words  distinct\n"
        "a.txt      3         2\n"
        "b.txt      2         2\n"
        "2 texts, 5 words, 3 distinct\n"
    )
    assert result.returncode == 0


def run(capsys: pytest.CaptureFixture[str], *args: str) -> str:
    """What `wordtally-corpus` prints on success."""
    assert main(list(args)) == 0
    return capsys.readouterr().out


def test_texts_are_txt_and_md_files_at_any_depth(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {"a.txt": "one", "part/two/b.md": "two", "c.csv": "three"})
    assert run(capsys, "index", str(tmp_path)).startswith("indexed 2 texts:")
    assert run(capsys, "list", str(tmp_path)) == (
        "name           words  distinct\n"
        "a.txt              1         1\n"
        "part/two/b.md      1         1\n"
        "2 texts, 2 words, 2 distinct\n"
    )


def test_folders_whose_name_starts_with_a_dot_are_passed_over(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(
        tmp_path,
        {
            "a.txt": "one",
            ".drafts/b.txt": "two",
            ".wordtally/c.txt": "three",
            "part/.drafts/d.txt": "four",
            "part/.wordtally/e.txt": "five",
        },
    )
    assert run(capsys, "index", str(tmp_path)).startswith("indexed 1 texts:")


def test_links_out_of_the_folder_are_not_followed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    outside = write(tmp_path / "outside", {"o.txt": "one"})
    folder = write(tmp_path / "notes", {"a.txt": "two"})
    (folder / "file.txt").symlink_to(outside / "o.txt")
    (folder / "linked").symlink_to(outside, target_is_directory=True)
    assert run(capsys, "index", str(folder)).startswith("indexed 1 texts:")


def test_a_folder_with_no_text_has_an_empty_index(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(capsys, "index", str(tmp_path)) == (
        "indexed 0 texts: 0 new, 0 changed, 0 removed, 0 unchanged\n"
    )
    assert run(capsys, "list", str(tmp_path)).endswith("\n0 texts, 0 words, 0 distinct\n")


def test_the_index_folder_ignores_itself(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(capsys, "index", str(tmp_path))
    ignore_file = tmp_path / ".wordtally" / ".gitignore"
    assert ignore_file.read_text(encoding="utf-8") == "*\n"


def test_list_keeps_columns_aligned_under_a_long_name(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {"a-long-name.txt": "one two " * 50_000, "b.txt": "one"})
    run(capsys, "index", str(tmp_path))
    assert run(capsys, "list", str(tmp_path)) == (
        "name              words  distinct\n"
        "a-long-name.txt  100000         2\n"
        "b.txt                 1         1\n"
        "2 texts, 100001 words, 2 distinct\n"
    )


SORTED_BY = {
    "a.txt": "one one",
    "b.txt": "one two three",
    "c.txt": "one one one one one",
    "d.txt": "one two three",
}


@pytest.mark.parametrize(
    ("column", "order"),
    [
        ("words", ["c.txt", "b.txt", "d.txt", "a.txt"]),
        ("distinct", ["b.txt", "d.txt", "a.txt", "c.txt"]),
    ],
)
def test_list_sort_puts_the_largest_first_and_breaks_ties_by_name(
    column: str, order: list[str], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, SORTED_BY)
    run(capsys, "index", str(tmp_path))
    lines = run(capsys, "list", "--sort", column, str(tmp_path)).splitlines()
    assert [line.split()[0] for line in lines[1:-1]] == order


def test_list_json_prints_one_object_on_one_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    out = run(capsys, "list", "--json", str(tmp_path))
    assert out.count("\n") == 1
    assert json.loads(out) == {
        "texts": [
            {"name": "a.txt", "words": 3, "distinct": 2},
            {"name": "b.txt", "words": 2, "distinct": 2},
        ],
        "total": {"texts": 2, "words": 5, "distinct": 3},
    }
    write(tmp_path, {"café.txt": "one"})
    run(capsys, "index", str(tmp_path))
    assert '"café.txt"' in run(capsys, "list", "--json", str(tmp_path))


def test_list_answers_from_the_index_without_reading_the_texts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    before = run(capsys, "list", str(tmp_path))
    write(tmp_path, {"a.txt": "one two three four"})
    (tmp_path / "b.txt").unlink()
    assert run(capsys, "list", str(tmp_path)) == before


def test_an_index_run_that_is_cut_off_leaves_the_index_as_it_was(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    before = run(capsys, "list", str(tmp_path))
    write(tmp_path, {"a.txt": "one two three four", "b.txt": "five"})
    read_bytes = Path.read_bytes
    read: list[Path] = []

    def cut_off_at_the_second_text(path: Path) -> bytes:
        read.append(path)
        if len(read) == 2:
            raise KeyboardInterrupt
        return read_bytes(path)

    monkeypatch.setattr(Path, "read_bytes", cut_off_at_the_second_text)
    with pytest.raises(KeyboardInterrupt):
        main(["index", str(tmp_path)])
    assert run(capsys, "list", str(tmp_path)) == before


@pytest.mark.parametrize("command", ["index", "list"])
def test_a_folder_that_is_not_one_is_an_error(
    command: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    file = write(tmp_path, NOTES) / "a.txt"
    assert main([command, str(file)]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"wordtally-corpus: {file} is not a folder\n"
    assert captured.out == ""


@pytest.mark.parametrize("left_behind", [[], [".wordtally/index.db"]])
def test_list_without_an_index_is_an_error_and_creates_nothing(
    left_behind: list[str], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # The empty file is what a first `index` leaves when it is cut off.
    write(tmp_path, {name: "" for name in left_behind} | NOTES)
    before = sorted(tmp_path.rglob("*"))
    assert main(["list", str(tmp_path)]) == 1
    captured = capsys.readouterr()
    assert captured.err == (
        f"wordtally-corpus: no index in {tmp_path}; run: wordtally-corpus index {tmp_path}\n"
    )
    assert captured.out == ""
    assert sorted(tmp_path.rglob("*")) == before
