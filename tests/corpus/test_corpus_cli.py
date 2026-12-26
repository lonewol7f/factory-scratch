import json
import os
import sqlite3
import subprocess
import sys
from collections.abc import Callable, Iterator
from contextlib import closing, suppress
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


@pytest.mark.parametrize("linked", [".gitignore", ".wordtally"])
def test_index_does_not_write_through_a_link_in_the_index_folder(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], linked: str
) -> None:
    folder = write(tmp_path / "notes", {"a.txt": "cat"})
    victim = tmp_path / "victim.cfg"
    victim.write_text("keep me", encoding="utf-8")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    if linked == ".wordtally":
        link = folder / ".wordtally"
        link.symlink_to(elsewhere, target_is_directory=True)
    else:
        link = folder / ".wordtally" / ".gitignore"
        link.parent.mkdir()
        link.symlink_to(victim)
    assert main(["index", str(folder)]) == 1
    assert str(link) in capsys.readouterr().err
    assert victim.read_text(encoding="utf-8") == "keep me"
    assert list(elsewhere.iterdir()) == []


@pytest.mark.parametrize("options", [[], ["--full"]])
@pytest.mark.parametrize("target", ["kept", "missing"])
def test_a_linked_ignore_file_is_refused_and_named_as_the_folder_was_typed(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    options: list[str],
    target: str,
) -> None:
    write(tmp_path / "notes", NOTES)
    write(tmp_path, {"kept": "keep me"})
    link = tmp_path / "notes" / ".wordtally" / ".gitignore"
    link.parent.mkdir()
    link.symlink_to(tmp_path / target)
    monkeypatch.chdir(tmp_path)
    assert main(["index", "./notes", *options]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "wordtally-corpus: ./notes/.wordtally/.gitignore is a link and is not followed\n"
    )
    assert (tmp_path / "kept").read_bytes() == b"keep me"
    assert not (tmp_path / "missing").exists()
    assert link.is_symlink()
    assert list(link.parent.iterdir()) == [link]


def another_program_s_database(path: Path) -> None:
    """A SQLite database at `path` with a table and a row of its own, and no version set."""
    with closing(sqlite3.connect(path)) as db:
        db.execute("CREATE TABLE notes (body TEXT)")
        db.execute("INSERT INTO notes VALUES ('keep me')")
        db.commit()


def test_index_leaves_the_database_a_linked_index_leads_to_as_it_was(tmp_path: Path) -> None:
    folder = write(tmp_path / "notes", {"a.txt": "cat"})
    victim = tmp_path / "victim"
    another_program_s_database(victim)
    before = victim.read_bytes()
    (folder / ".wordtally").mkdir()
    (folder / ".wordtally" / "index.db").symlink_to(victim)
    main(["index", str(folder)])
    assert victim.read_bytes() == before


def plain_text(path: Path) -> None:
    path.write_bytes(b"keep me\n")


def nothing(path: Path) -> None:
    pass


@pytest.mark.parametrize("options", [[], ["--full"]])
@pytest.mark.parametrize("make", [nothing, another_program_s_database, plain_text])
def test_a_linked_index_is_refused_before_anything_is_written(
    make: Callable[[Path], None],
    options: list[str],
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write(tmp_path / "notes", NOTES)
    target = tmp_path / "target"
    make(target)
    before = target.read_bytes() if target.exists() else None
    link = tmp_path / "notes" / ".wordtally" / "index.db"
    link.parent.mkdir()
    link.symlink_to(target)
    monkeypatch.chdir(tmp_path)
    assert main(["index", "notes", *options]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "wordtally-corpus: notes/.wordtally/index.db is a link and is not followed\n"
    )
    assert (target.read_bytes() if target.exists() else None) == before
    assert link.is_symlink()
    assert list(link.parent.iterdir()) == [link]


def held(folder: Path) -> dict[str, bytes]:
    """The bytes of each file in `folder`, by name."""
    return {path.name: path.read_bytes() for path in folder.iterdir()}


@pytest.mark.parametrize(
    "command",
    [
        ["index"],
        ["index", "--full"],
        ["status"],
        ["list"],
        ["search", "cat"],
        ["keywords"],
        ["alike", "a.txt"],
        ["report"],
        ["report", "--out", "report.md"],
    ],
)
def test_a_linked_index_folder_is_refused_by_every_command(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    command: list[str],
) -> None:
    write(tmp_path / "notes", NOTES)
    run(capsys, "index", str(write(tmp_path / "other", NOTES)))
    other = tmp_path / "other" / ".wordtally"
    (tmp_path / "notes" / ".wordtally").symlink_to(other, target_is_directory=True)
    before = held(other)
    monkeypatch.chdir(tmp_path)
    name, *options = command
    assert main([name, "notes", *options]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "wordtally-corpus: notes/.wordtally is a link and is not followed\n"
    assert held(other) == before
    assert not (tmp_path / "report.md").exists()


@pytest.mark.parametrize(
    "command",
    [["status"], ["list"], ["search", "cat"], ["keywords"], ["alike", "a.txt"], ["report"]],
)
def test_a_linked_index_is_not_opened_by_the_commands_that_read_it(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    command: list[str],
) -> None:
    write(tmp_path / "notes", NOTES)
    run(capsys, "index", str(write(tmp_path / "other", NOTES)))
    other = tmp_path / "other" / ".wordtally"
    link = tmp_path / "notes" / ".wordtally" / "index.db"
    link.parent.mkdir()
    link.symlink_to(other / "index.db")
    before = held(other)
    monkeypatch.chdir(tmp_path)
    name, *options = command
    assert main([name, "notes", *options]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "wordtally-corpus: notes/.wordtally/index.db is a link and is not followed\n"
    )
    assert held(other) == before


def test_index_builds_the_index_once_a_refused_link_is_deleted(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = write(tmp_path / "notes", NOTES)
    link = folder / ".wordtally" / "index.db"
    link.parent.mkdir()
    link.symlink_to(tmp_path / "missing")
    assert main(["index", str(folder)]) == 1
    capsys.readouterr()
    link.unlink()
    assert run(capsys, "index", str(folder)) == (
        "indexed 2 texts: 2 new, 0 changed, 0 removed, 0 unchanged\n"
    )


@pytest.mark.parametrize("command", [["index"], ["index", "--full"], ["list"]])
@pytest.mark.parametrize(
    "name",
    ["index.db-journal", "index.db-wal", "index.db-shm", "index.db.new", "index.db.new-journal"],
)
def test_a_link_at_a_file_beside_the_index_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str, command: list[str]
) -> None:
    folder = write(tmp_path / "notes", NOTES)
    run(capsys, "index", str(folder))
    write(tmp_path, {"kept": "keep me"})
    link = folder / ".wordtally" / name
    link.symlink_to(tmp_path / "kept")
    verb, *options = command
    assert main([verb, str(folder), *options]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"wordtally-corpus: {link} is a link and is not followed\n"
    assert (tmp_path / "kept").read_bytes() == b"keep me"
    assert link.is_symlink()


@pytest.mark.parametrize("command", ["index", "list"])
@pytest.mark.parametrize("target", ["notes/inside", "nothing"])
def test_a_linked_index_folder_is_refused_wherever_it_leads(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], command: str, target: str
) -> None:
    folder = write(tmp_path / "notes", NOTES)
    (folder / "inside").mkdir()
    link = folder / ".wordtally"
    link.symlink_to(tmp_path / target, target_is_directory=True)
    assert main([command, str(folder)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"wordtally-corpus: {link} is a link and is not followed\n"
    assert list((folder / "inside").iterdir()) == []
    assert not (tmp_path / "nothing").exists()
    link.unlink()
    assert run(capsys, "index", str(folder)) == (
        "indexed 2 texts: 2 new, 0 changed, 0 removed, 0 unchanged\n"
    )


def test_index_replaces_an_ignore_file_without_writing_into_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {"kept": "keep me"})
    ignore_file = tmp_path / "notes" / ".wordtally" / ".gitignore"
    ignore_file.parent.mkdir(parents=True)
    ignore_file.hardlink_to(tmp_path / "kept")
    run(capsys, "index", str(tmp_path / "notes"))
    assert ignore_file.read_text(encoding="utf-8") == "*\n"
    assert (tmp_path / "kept").read_text(encoding="utf-8") == "keep me"


@pytest.mark.parametrize("command", ["index", "list"])
def test_a_folder_of_texts_that_is_a_link_is_followed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], command: str
) -> None:
    write(tmp_path / "notes", NOTES)
    (tmp_path / "link").symlink_to("notes")
    run(capsys, "index", str(tmp_path / "link"))
    run(capsys, command, str(tmp_path / "link"))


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


def test_list_aligns_the_columns_after_a_name_with_wide_characters(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {"a.txt": "cat cat dog", "\u65e5\u8a18.txt": "cat"})
    run(capsys, "index", str(tmp_path))
    assert run(capsys, "list", str(tmp_path)) == (
        "name      words  distinct\n"
        "a.txt         3         2\n"
        "\u65e5\u8a18.txt      1         1\n"
        "2 texts, 4 words, 2 distinct\n"
    )


def test_list_gives_a_separate_accent_no_column(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {"a.txt": "cat cat dog", "cafe\u0301.txt": "cat"})
    run(capsys, "index", str(tmp_path))
    assert run(capsys, "list", str(tmp_path)) == (
        "name      words  distinct\n"
        "a.txt         3         2\n"
        "cafe\u0301.txt      1         1\n"
        "2 texts, 4 words, 2 distinct\n"
    )


def test_list_pads_a_name_stored_in_parts_as_the_name_stored_whole(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # A Korean syllable as its three letters, and a kana with a separate voicing mark.
    write(tmp_path, {"\u1112\u1161\u11ab.txt": "cat", "\u304b\u3099.txt": "cat"})
    run(capsys, "index", str(tmp_path))
    assert run(capsys, "list", str(tmp_path)) == (
        "name    words  distinct\n"
        "\u1112\u1161\u11ab.txt      1         1\n"
        "\u304b\u3099.txt      1         1\n"
        "2 texts, 2 words, 1 distinct\n"
    )


@pytest.mark.parametrize(
    "name",
    ["\u0b95\u0bca\u0b9f\u0bbf.txt", "\u0b95\u0bc6\u0bbe\u0b9f\u0bbf.txt"],
    ids=["whole", "in parts"],
)
def test_list_pads_a_vowel_sign_stored_in_two_parts_as_one(
    name: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {name: "cat"})
    run(capsys, "index", str(tmp_path))
    assert run(capsys, "list", str(tmp_path)) == (
        f"name      words  distinct\n{name}      1         1\n1 texts, 1 words, 1 distinct\n"
    )


@pytest.mark.parametrize(
    "invisible", ["\u200c", "\u061c"], ids=["zero width non-joiner", "arabic letter mark"]
)
def test_list_gives_an_invisible_character_no_column(
    invisible: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # A Persian name, which takes 11 columns with the invisible character in it.
    name = f"\u0645\u06cc{invisible}\u062e\u0648\u0627\u0647\u0645.txt"
    write(tmp_path, {name: "cat"})
    run(capsys, "index", str(tmp_path))
    assert run(capsys, "list", str(tmp_path)) == (
        f"name         words  distinct\n{name}      1         1\n1 texts, 1 words, 1 distinct\n"
    )


@pytest.mark.parametrize("sort", ["name", "words"])
def test_list_aligns_every_row_and_prints_each_name_as_the_index_has_it(
    sort: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {"a.txt": "cat cat dog", "cafe\u0301.txt": "cat", "\u65e5\u8a18.txt": "cat"})
    run(capsys, "index", str(tmp_path))
    assert run(capsys, "list", "--sort", sort, str(tmp_path)) == (
        "name      words  distinct\n"
        "a.txt         3         2\n"
        "cafe\u0301.txt      1         1\n"
        "\u65e5\u8a18.txt      1         1\n"
        "3 texts, 5 words, 2 distinct\n"
    )
    listed = json.loads(run(capsys, "list", "--json", str(tmp_path)))
    assert [text["name"] for text in listed["texts"]] == [
        "a.txt",
        "cafe\u0301.txt",
        "\u65e5\u8a18.txt",
    ]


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


@pytest.mark.parametrize("full", [[], ["--full"]])
def test_an_index_run_that_is_cut_off_leaves_the_index_as_it_was(
    full: list[str],
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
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
        main(["index", *full, str(tmp_path)])
    assert run(capsys, "list", str(tmp_path)) == before


@pytest.mark.parametrize(
    "command", [["index"], ["list"], ["status"], ["search", "cat"], ["keywords"], ["alike", "a"]]
)
def test_a_folder_that_is_not_one_is_an_error(
    command: list[str], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    file = write(tmp_path, NOTES) / "a.txt"
    assert main([command[0], str(file), *command[1:]]) == 1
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


@pytest.mark.parametrize("command", [["status"], ["search", "cat"], ["keywords"], ["alike", "a"]])
def test_status_and_search_without_an_index_are_errors(
    command: list[str], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    assert main([command[0], str(tmp_path), *command[1:]]) == 1
    captured = capsys.readouterr()
    assert captured.err == (
        f"wordtally-corpus: no index in {tmp_path}; run: wordtally-corpus index {tmp_path}\n"
    )
    assert captured.out == ""


def test_index_counts_what_is_new_changed_removed_and_unchanged(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES | {"c.txt": "eel"})
    run(capsys, "index", str(tmp_path))
    write(tmp_path, {"a.txt": "one two three four", "d.txt": "fish"})
    (tmp_path / "b.txt").unlink()
    assert run(capsys, "index", str(tmp_path)) == (
        "indexed 3 texts: 1 new, 1 changed, 1 removed, 1 unchanged\n"
    )
    assert run(capsys, "list", str(tmp_path)) == (
        "name   words  distinct\n"
        "a.txt      4         4\n"
        "c.txt      1         1\n"
        "d.txt      1         1\n"
        "3 texts, 6 words, 6 distinct\n"
    )


def test_a_second_index_does_not_read_an_unchanged_text(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    # Changes neither the size nor the time of last change, and reading it would fail.
    (tmp_path / "a.txt").chmod(0)
    assert run(capsys, "index", str(tmp_path)) == (
        "indexed 2 texts: 0 new, 0 changed, 0 removed, 2 unchanged\n"
    )


def move_time(path: Path) -> None:
    """Move the time of last change of `path` without changing its content."""
    later = path.stat().st_mtime_ns + 1_000_000_000
    os.utime(path, ns=(later, later))


def test_a_text_whose_time_alone_moved_is_unchanged_and_not_read_again(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    move_time(tmp_path / "a.txt")
    unchanged = "indexed 2 texts: 0 new, 0 changed, 0 removed, 2 unchanged\n"
    assert run(capsys, "index", str(tmp_path)) == unchanged
    # The index has the new time now, so the next run has no reason to read it.
    (tmp_path / "a.txt").chmod(0)
    assert run(capsys, "index", str(tmp_path)) == unchanged


def test_a_text_that_is_not_utf8_is_skipped_and_the_rest_indexed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    (tmp_path / "bad.txt").write_bytes(b"caf\xe9")
    assert main(["index", str(tmp_path)]) == 1
    captured = capsys.readouterr()
    assert captured.err == "wordtally-corpus: skipped bad.txt: not UTF-8 text\n"
    assert captured.out == "indexed 2 texts: 2 new, 0 changed, 0 removed, 0 unchanged\n"


def test_a_text_that_cannot_be_read_is_skipped_with_the_reason(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES | {"c.txt": "eel"})
    (tmp_path / "c.txt").chmod(0)
    assert main(["index", str(tmp_path)]) == 1
    captured = capsys.readouterr()
    assert captured.err == "wordtally-corpus: skipped c.txt: Permission denied\n"
    assert captured.out == "indexed 2 texts: 2 new, 0 changed, 0 removed, 0 unchanged\n"


def test_an_indexed_text_that_becomes_invalid_utf8_is_removed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    (tmp_path / "b.txt").write_bytes(b"caf\xe9")
    assert main(["index", str(tmp_path)]) == 1
    assert capsys.readouterr().out == (
        "indexed 1 texts: 0 new, 0 changed, 1 removed, 1 unchanged\n"
    )
    assert run(capsys, "list", str(tmp_path)).endswith("\n1 texts, 3 words, 2 distinct\n")


def test_status_of_a_current_index_is_up_to_date(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    assert run(capsys, "status", str(tmp_path)) == "up to date: 2 texts\n"
    move_time(tmp_path / "a.txt")
    assert run(capsys, "status", str(tmp_path)) == "up to date: 2 texts\n"


def test_status_names_each_text_concerned_and_changes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    before = run(capsys, "list", str(tmp_path))
    write(tmp_path, {"a.txt": "one two three four", "c.txt": "eel"})
    out_of_date = "out of date: 1 new, 1 changed, 0 removed\nchanged a.txt\nnew c.txt\n"
    for _ in range(2):
        assert main(["status", str(tmp_path)]) == 3
        assert capsys.readouterr().out == out_of_date
    assert run(capsys, "list", str(tmp_path)) == before


def test_status_counts_a_deleted_text_and_one_index_would_drop_as_removed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES | {"c.txt": "eel"})
    run(capsys, "index", str(tmp_path))
    (tmp_path / "b.txt").unlink()
    (tmp_path / "c.txt").write_bytes(b"caf\xe9")
    assert main(["status", str(tmp_path)]) == 3
    assert capsys.readouterr().out == (
        "out of date: 0 new, 0 changed, 2 removed\nremoved b.txt\nremoved c.txt\n"
    )


def test_status_says_nothing_of_a_text_index_would_skip_and_does_not_have(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    (tmp_path / "bad.txt").write_bytes(b"caf\xe9")
    assert main(["status", str(tmp_path)]) == 0
    captured = capsys.readouterr()
    assert captured.out == "up to date: 2 texts\n"
    assert captured.err == ""


def test_status_does_not_store_a_moved_time(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    move_time(tmp_path / "a.txt")
    run(capsys, "status", str(tmp_path))
    # The index still has the old time, so `index` has to read the text, and can't.
    (tmp_path / "a.txt").chmod(0)
    assert main(["index", str(tmp_path)]) == 1
    assert capsys.readouterr().err == "wordtally-corpus: skipped a.txt: Permission denied\n"


def test_a_text_in_a_folder_that_cannot_be_entered_is_skipped(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {"part/a.txt": "one"})
    # The folder can be listed, but no file in it can be reached.
    (tmp_path / "part").chmod(0o600)
    try:
        assert main(["index", str(tmp_path)]) == 1
    finally:
        (tmp_path / "part").chmod(0o700)
    assert capsys.readouterr().err == "wordtally-corpus: skipped part/a.txt: Permission denied\n"


def test_an_indexed_text_in_a_folder_that_cannot_be_listed_is_skipped_and_removed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {"a.txt": "one", "part/b.txt": "two"})
    run(capsys, "index", str(tmp_path))
    (tmp_path / "part").chmod(0)
    try:
        assert main(["index", str(tmp_path)]) == 1
    finally:
        (tmp_path / "part").chmod(0o700)
    captured = capsys.readouterr()
    assert captured.err == "wordtally-corpus: skipped part/b.txt: Permission denied\n"
    assert captured.out == "indexed 1 texts: 0 new, 0 changed, 1 removed, 1 unchanged\n"


def test_every_indexed_text_is_named_when_the_folder_itself_cannot_be_listed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {"b.txt": "one", "part/a.txt": "two"})
    run(capsys, "index", str(tmp_path))
    # It can still be entered, so the index in it can be reached.
    tmp_path.chmod(0o300)
    try:
        assert main(["index", str(tmp_path)]) == 1
    finally:
        tmp_path.chmod(0o700)
    captured = capsys.readouterr()
    assert captured.err == (
        "wordtally-corpus: skipped b.txt: Permission denied\n"
        "wordtally-corpus: skipped part/a.txt: Permission denied\n"
    )
    assert captured.out == "indexed 0 texts: 0 new, 0 changed, 2 removed, 0 unchanged\n"


def test_a_folder_that_cannot_be_listed_is_named_when_the_index_has_none_of_its_texts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {"a.txt": "one", "shut/b.txt": "two"})
    (tmp_path / "shut").chmod(0)
    try:
        assert main(["index", str(tmp_path)]) == 1
        captured = capsys.readouterr()
        assert captured.err == "wordtally-corpus: skipped shut: Permission denied\n"
        assert captured.out == "indexed 1 texts: 1 new, 0 changed, 0 removed, 0 unchanged\n"
        # A folder is no text, so it alone doesn't make the index out of date.
        assert run(capsys, "status", str(tmp_path)) == "up to date: 1 texts\n"
    finally:
        (tmp_path / "shut").chmod(0o700)


def test_each_folder_that_cannot_be_listed_is_named_by_its_path(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {"part/shut/a.txt": "one", "other/shut/b.txt": "two"})
    shut = [tmp_path / "part" / "shut", tmp_path / "other" / "shut"]
    for folder in shut:
        folder.chmod(0)
    try:
        assert main(["index", str(tmp_path)]) == 1
    finally:
        for folder in shut:
            folder.chmod(0o700)
    assert capsys.readouterr().err == (
        "wordtally-corpus: skipped other/shut: Permission denied\n"
        "wordtally-corpus: skipped part/shut: Permission denied\n"
    )


def test_a_folder_is_named_once_the_index_no_longer_holds_its_texts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {"a.txt": "one", "part/b.txt": "two"})
    run(capsys, "index", str(tmp_path))
    (tmp_path / "part").chmod(0)
    try:
        assert main(["index", str(tmp_path)]) == 1
        first = capsys.readouterr()
        assert main(["index", str(tmp_path)]) == 1
        second = capsys.readouterr()
    finally:
        (tmp_path / "part").chmod(0o700)
    assert first.err == "wordtally-corpus: skipped part/b.txt: Permission denied\n"
    assert first.out == "indexed 1 texts: 0 new, 0 changed, 1 removed, 1 unchanged\n"
    assert second.err == "wordtally-corpus: skipped part: Permission denied\n"
    assert second.out == "indexed 1 texts: 0 new, 0 changed, 0 removed, 1 unchanged\n"


def test_the_folder_itself_is_named_as_a_dot_when_it_cannot_be_listed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    # It can still be entered and written to, so the index can be made in it.
    tmp_path.chmod(0o300)
    try:
        assert main(["index", str(tmp_path)]) == 1
    finally:
        tmp_path.chmod(0o700)
    captured = capsys.readouterr()
    assert captured.err == "wordtally-corpus: skipped .: Permission denied\n"
    assert captured.out == "indexed 0 texts: 0 new, 0 changed, 0 removed, 0 unchanged\n"


def test_a_folder_that_cannot_be_listed_is_not_named_when_its_name_starts_with_a_dot(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {"a.txt": "one", ".shut/b.txt": "two"})
    (tmp_path / ".shut").chmod(0)
    try:
        assert main(["index", str(tmp_path)]) == 0
    finally:
        (tmp_path / ".shut").chmod(0o700)
    assert capsys.readouterr().err == ""


WORDS = {"a.txt": "a an ant bear bear crane", "b.txt": "Bear deer ox"}


def ignore_file(folder: Path, content: str) -> str:
    """An `--ignore` file beside the texts, which is no text itself."""
    path = folder / "ignored.list"
    path.write_text(content, encoding="utf-8")
    return str(path)


def test_min_length_and_ignore_leave_words_out_of_each_text_and_the_total(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, WORDS)
    ignored = ignore_file(tmp_path, "BEAR\n")
    run(capsys, "index", "--min-length", "4", "--ignore", ignored, str(tmp_path))
    assert run(capsys, "list", str(tmp_path)) == (
        "name   words  distinct\n"
        "a.txt      1         1\n"
        "b.txt      1         1\n"
        "2 texts, 2 words, 2 distinct\n"
    )


def test_a_later_index_keeps_the_settings_after_the_ignore_file_is_gone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, WORDS)
    ignored = ignore_file(tmp_path, "bear")
    run(capsys, "index", "--min-length", "4", "--ignore", ignored, str(tmp_path))
    Path(ignored).unlink()
    write(tmp_path, {"c.txt": "ox bear heron"})
    assert run(capsys, "index", str(tmp_path)) == (
        "indexed 3 texts: 1 new, 0 changed, 0 removed, 2 unchanged\n"
    )
    assert run(capsys, "list", str(tmp_path)).endswith(
        "c.txt      1         1\n3 texts, 3 words, 3 distinct\n"
    )


def test_a_changed_setting_reads_every_text_again_and_counts_it_changed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, WORDS)
    ignored = ignore_file(tmp_path, "bear")
    run(capsys, "index", "--min-length", "4", "--ignore", ignored, str(tmp_path))
    assert run(capsys, "index", "--min-length", "2", str(tmp_path)) == (
        "indexed 2 texts: 0 new, 2 changed, 0 removed, 0 unchanged\n"
    )
    assert run(capsys, "list", str(tmp_path)) == (
        "name   words  distinct\n"
        "a.txt      3         3\n"
        "b.txt      2         2\n"
        "2 texts, 5 words, 5 distinct\n"
    )


def test_a_setting_that_comes_to_the_same_changes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, WORDS)
    ignored = ignore_file(tmp_path, "bear\ncat-flap\n")
    run(capsys, "index", "--min-length", "4", "--ignore", ignored, str(tmp_path))
    unchanged = "indexed 2 texts: 0 new, 0 changed, 0 removed, 2 unchanged\n"
    assert run(capsys, "index", "--min-length", "4", str(tmp_path)) == unchanged
    ignore_file(tmp_path, "FLAP\nCat\nBear\n")
    assert run(capsys, "index", "--ignore", ignored, str(tmp_path)) == unchanged


def test_a_byte_order_mark_is_no_part_of_the_first_ignored_word(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {"a.txt": "bear crane"})
    ignored = ignore_file(tmp_path, "\ufeffbear\n")
    run(capsys, "index", "--ignore", ignored, str(tmp_path))
    assert run(capsys, "list", str(tmp_path)).endswith("1 texts, 1 words, 1 distinct\n")


def test_full_builds_the_index_anew_with_only_the_options_given(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, WORDS)
    run(capsys, "index", "--min-length", "4", str(tmp_path))
    assert run(capsys, "index", "--full", str(tmp_path)) == (
        "indexed 2 texts: 2 new, 0 changed, 0 removed, 0 unchanged\n"
    )
    assert run(capsys, "list", str(tmp_path)).endswith("2 texts, 9 words, 7 distinct\n")


def test_an_index_of_another_version_is_only_rebuilt_in_full(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    listed = run(capsys, "list", str(tmp_path))
    with closing(sqlite3.connect(tmp_path / ".wordtally" / "index.db")) as db:
        db.execute("PRAGMA user_version = 99")
    for command in (["list"], ["status"], ["index"], ["search", "cat"]):
        assert main([command[0], str(tmp_path), *command[1:]]) == 1
        captured = capsys.readouterr()
        assert captured.err == (
            f"wordtally-corpus: the index in {tmp_path} is of another version; "
            f"run: wordtally-corpus index --full {tmp_path}\n"
        )
        assert captured.out == ""
    assert run(capsys, "index", "--full", str(tmp_path)) == (
        "indexed 2 texts: 2 new, 0 changed, 0 removed, 0 unchanged\n"
    )
    assert run(capsys, "list", str(tmp_path)) == listed


def overwrite(path: Path) -> None:
    path.write_bytes(b"this is no database\n" * 500)


def cut_short(path: Path) -> None:
    assert path.stat().st_size > 5000
    os.truncate(path, 5000)


@pytest.mark.parametrize("damage", [overwrite, cut_short])
def test_full_rebuilds_a_damaged_index(
    damage: Callable[[Path], None], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    listed = run(capsys, "list", str(tmp_path))
    damage(tmp_path / ".wordtally" / "index.db")
    assert main(["index", "--full", str(tmp_path)]) == 0
    captured = capsys.readouterr()
    assert captured.out == "indexed 2 texts: 2 new, 0 changed, 0 removed, 0 unchanged\n"
    assert captured.err == ""
    assert run(capsys, "list", str(tmp_path)) == listed
    assert run(capsys, "index", str(tmp_path)) == (
        "indexed 2 texts: 0 new, 0 changed, 0 removed, 2 unchanged\n"
    )


def test_full_on_a_damaged_index_uses_only_the_options_given(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {"a.txt": "one two three four five", "b.txt": "six seven"})
    ignored = ignore_file(tmp_path, "three\n")
    run(capsys, "index", "--min-length", "5", "--ignore", ignored, str(tmp_path))
    overwrite(tmp_path / ".wordtally" / "index.db")
    run(capsys, "index", "--full", "--min-length", "4", str(tmp_path))
    # three, four, five and seven are left; one, two and six are shorter than 4.
    assert run(capsys, "list", str(tmp_path)).endswith("2 texts, 4 words, 4 distinct\n")


def test_full_rebuilds_an_empty_index_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    (tmp_path / ".wordtally" / "index.db").write_bytes(b"")
    assert run(capsys, "index", "--full", str(tmp_path)) == (
        "indexed 2 texts: 2 new, 0 changed, 0 removed, 0 unchanged\n"
    )


def kill_an_index_run_at(name: str, folder: Path) -> None:
    """Run `index` on `folder` in a process that dies when it comes to read the text `name`."""
    script = f"""
import os
from pathlib import Path
from wordtally.corpus.cli import main

read_bytes = Path.read_bytes
Path.read_bytes = lambda path: os._exit(9) if path.name == {name!r} else read_bytes(path)
main(["index", "."])
"""
    assert subprocess.run([sys.executable, "-c", script], cwd=folder, check=False).returncode == 9


def leave_half_written(database: Path) -> None:
    """Die in the middle of a SQLite transaction on the index at `database`, as an earlier build
    of the command could: part of the change is in the file, and its journal is beside it.
    """
    # A cache of one page, so the change is written into the file before it is committed.
    script = """
import os, sqlite3, sys
db = sqlite3.connect(sys.argv[1], isolation_level=None)
db.execute("PRAGMA cache_size = 1")
db.execute("BEGIN")
db.execute("UPDATE texts SET lines = ?", ("word " * 100_000,))
os._exit(9)
"""
    command = [sys.executable, "-c", script, str(database)]
    before = database.read_bytes()
    assert subprocess.run(command, check=False).returncode == 9
    assert database.read_bytes() != before
    assert database.with_name(f"{database.name}-journal").is_file()


def test_full_takes_nothing_from_the_journal_of_a_cut_off_run(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    leave_half_written(tmp_path / ".wordtally" / "index.db")
    (tmp_path / "a.txt").unlink()
    (tmp_path / "b.txt").unlink()
    write(tmp_path, {"c.txt": "fish"})
    assert run(capsys, "index", "--full", str(tmp_path)) == (
        "indexed 1 texts: 1 new, 0 changed, 0 removed, 0 unchanged\n"
    )
    assert run(capsys, "list", str(tmp_path)) == (
        "name   words  distinct\nc.txt      1         1\n1 texts, 1 words, 1 distinct\n"
    )


@pytest.mark.parametrize("full", [[], ["--full"]])
@pytest.mark.parametrize(
    ("content", "reason"),
    [(None, "No such file or directory"), (b"caf\xe9", "not UTF-8 text")],
)
def test_an_ignore_file_that_cannot_be_used_leaves_the_index_as_it_was(
    full: list[str],
    content: bytes | None,
    reason: str,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", "--min-length", "4", str(tmp_path))
    before = run(capsys, "list", str(tmp_path))
    ignored = tmp_path / "ignored.list"
    if content is not None:
        ignored.write_bytes(content)
    assert main(["index", *full, "--ignore", str(ignored), str(tmp_path)]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"wordtally-corpus: can't read {ignored}: {reason}\n"
    assert captured.out == ""
    assert run(capsys, "list", str(tmp_path)) == before


def test_a_min_length_under_1_is_a_usage_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    with pytest.raises(SystemExit) as stopped:
        main(["index", "--min-length", "0", str(tmp_path)])
    assert stopped.value.code == 2
    assert capsys.readouterr().out == ""


def searched(
    folder: Path, capsys: pytest.CaptureFixture[str], texts: dict[str, str] = NOTES
) -> str:
    """`folder`, holding `texts` and indexed, as the argument to give `search`."""
    write(folder, texts)
    run(capsys, "index", str(folder))
    return str(folder)


def test_search_lists_the_texts_that_have_every_word_with_their_counts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = searched(tmp_path, capsys)
    assert run(capsys, "search", folder, "dog") == "a.txt: 1 dog\nb.txt: 1 dog\n"
    assert run(capsys, "search", folder, "cat", "dog") == "a.txt: 2 cat, 1 dog\n"


def test_search_matches_words_whatever_their_case(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = searched(tmp_path, capsys)
    assert run(capsys, "search", folder, "DOG") == "a.txt: 1 dog\nb.txt: 1 dog\n"


def test_search_puts_the_most_occurrences_first_and_breaks_ties_by_name(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    texts = {"a.txt": "cat dog", "b.txt": "cat cat cat dog", "c.txt": "cat dog dog dog"}
    folder = searched(tmp_path, capsys, texts | {"d.txt": "cat cat dog dog dog"})
    assert run(capsys, "search", folder, "dog", "cat") == (
        "d.txt: 3 dog, 2 cat\nb.txt: 1 dog, 3 cat\nc.txt: 3 dog, 1 cat\na.txt: 1 dog, 1 cat\n"
    )


def test_search_any_lists_the_texts_that_have_at_least_one_word(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = searched(tmp_path, capsys, NOTES | {"c.txt": "eel"})
    assert run(capsys, "search", "--any", folder, "cat", "bird") == (
        "a.txt: 2 cat, 0 bird\nb.txt: 0 cat, 1 bird\n"
    )


LINES = "cats sat\n  a cat, sat  \nno match\n\tthe Cat ran\ncat again\n"


@pytest.mark.parametrize(
    ("most", "lines"),
    [
        ("1", "  2: a cat, sat\n"),
        ("2", "  2: a cat, sat\n  4: the Cat ran\n"),
    ],
)
def test_search_context_shows_the_first_lines_that_have_a_word(
    most: str, lines: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = searched(tmp_path, capsys, {"a.txt": LINES, "b.txt": "dog\ncat"})
    assert run(capsys, "search", "--context", most, folder, "cat") == (
        "a.txt: 3 cat\n" + lines + "b.txt: 1 cat\n  2: cat\n"
    )


def test_search_context_shows_the_lines_as_they_were_indexed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = searched(tmp_path, capsys)
    write(tmp_path, {"a.txt": "cat flap"})
    (tmp_path / "b.txt").unlink()
    assert run(capsys, "search", "--context", "1", folder, "dog") == (
        "a.txt: 1 dog\n  1: cat cat dog\nb.txt: 1 dog\n  1: dog bird\n"
    )


def test_search_context_shows_the_whole_line_with_the_words_the_index_leaves_out(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {"a.txt": "a big crane is up"})
    run(capsys, "index", "--min-length", "4", str(tmp_path))
    assert run(capsys, "search", "--context", "1", str(tmp_path), "crane") == (
        "a.txt: 1 crane\n  1: a big crane is up\n"
    )


@pytest.mark.parametrize(
    ("options", "lines"),
    [
        ([], [dict(), dict()]),
        (
            ["--context", "1"],
            [
                dict(lines=[dict(number=1, text="cat cat dog")]),
                dict(lines=[dict(number=1, text="dog bird")]),
            ],
        ),
    ],
)
def test_search_json_prints_one_object_on_one_line(
    options: list[str],
    lines: list[dict[str, object]],
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    folder = searched(tmp_path, capsys)
    out = run(capsys, "search", "--json", *options, folder, "dog")
    assert out.count("\n") == 1
    assert json.loads(out) == {
        "words": ["dog"],
        "texts": [
            {"name": "a.txt", "counts": {"dog": 1}, **lines[0]},
            {"name": "b.txt", "counts": {"dog": 1}, **lines[1]},
        ],
    }
    write(tmp_path, {"café.txt": "dog"})
    run(capsys, "index", folder)
    assert '"café.txt"' in run(capsys, "search", "--json", *options, folder, "dog")


@pytest.mark.parametrize(
    ("options", "printed"),
    [
        ([], "no text found\n"),
        (["--json"], '{"words": ["fish"], "texts": []}\n'),
    ],
)
def test_search_that_finds_no_text_says_so_and_exits_with_1(
    options: list[str], printed: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = searched(tmp_path, capsys)
    assert main(["search", *options, folder, "fish"]) == 1
    captured = capsys.readouterr()
    assert captured.out == printed
    assert captured.err == ""


@pytest.mark.parametrize("word", ["cat-flap", "cat!", ""])
def test_search_for_what_is_not_one_word_is_a_usage_error(
    word: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = searched(tmp_path, capsys)
    with pytest.raises(SystemExit) as stopped:
        main(["search", folder, word])
    assert stopped.value.code == 2
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("options", [[], ["--any"], ["--json"]])
@pytest.mark.parametrize("word", ["cat", "BEAR"])
def test_search_for_a_word_the_index_leaves_out_is_an_error(
    word: str, options: list[str], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, WORDS)
    ignored = ignore_file(tmp_path, "bear")
    run(capsys, "index", "--min-length", "4", "--ignore", ignored, str(tmp_path))
    assert main(["search", *options, str(tmp_path), "crane", word]) == 1
    captured = capsys.readouterr()
    assert captured.err == f'wordtally-corpus: the index leaves out "{word.lower()}"\n'
    assert captured.out == ""


def test_search_counts_a_word_given_twice_once(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = searched(tmp_path, capsys)
    assert run(capsys, "search", folder, "cat", "CAT") == "a.txt: 2 cat\n"
    out = run(capsys, "search", "--json", folder, "cat", "CAT")
    assert json.loads(out)["words"] == ["cat"]


def test_keywords_prints_the_words_that_set_each_text_apart(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    assert run(capsys, "keywords", str(tmp_path)) == "a.txt: cat, dog\nb.txt: bird, dog\n"


def test_the_installed_command_shows_the_weights_of_the_keywords(tmp_path: Path) -> None:
    write(tmp_path / "notes", NOTES)
    installed(tmp_path, "index", "notes")
    result = installed(tmp_path, "keywords", "--weights", "notes")
    assert result.stdout == (
        "a.txt: cat (0.9370), dog (0.3333)\nb.txt: bird (0.7027), dog (0.5000)\n"
    )
    assert result.returncode == 0


def test_keywords_of_a_named_text_are_those_it_has_among_all(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    out = run(capsys, "keywords", "--weights", str(tmp_path), "a.txt")
    assert out == "a.txt: cat (0.9370), dog (0.3333)\n"


@pytest.mark.parametrize(
    ("options", "line"),
    [([], "a.txt: a, b, c, d, e\n"), (["--top", "1"], "a.txt: a\n")],
)
def test_keywords_shows_five_words_or_as_many_as_top_says(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], options: list[str], line: str
) -> None:
    write(tmp_path, {"a.txt": "g f e d c b a"})
    run(capsys, "index", str(tmp_path))
    assert run(capsys, "keywords", *options, str(tmp_path)) == line


def test_keywords_of_a_text_without_a_word_says_so(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {"a.txt": "...", "b.txt": "dog"})
    run(capsys, "index", str(tmp_path))
    assert run(capsys, "keywords", str(tmp_path)) == "a.txt: (no words)\nb.txt: dog\n"


def test_keywords_of_a_corpus_with_no_text_prints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(capsys, "index", str(tmp_path))
    assert run(capsys, "keywords", str(tmp_path)) == ""


def test_keywords_json_prints_one_object_on_one_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES | {"c.md": ""})
    run(capsys, "index", str(tmp_path))
    out = run(capsys, "keywords", "--json", str(tmp_path))
    assert out.count("\n") == 1
    # With a third text, `cat` and `bird` are each in one of three.
    assert json.loads(out) == {
        "texts": [
            {
                "name": "a.txt",
                "keywords": [{"word": "cat", "weight": 1.1288}, {"word": "dog", "weight": 0.4292}],
            },
            {
                "name": "b.txt",
                "keywords": [{"word": "bird", "weight": 0.8466}, {"word": "dog", "weight": 0.6438}],
            },
            {"name": "c.md", "keywords": []},
        ]
    }


def test_alike_lists_the_other_texts_by_their_overlap(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    assert run(capsys, "alike", str(tmp_path), "a.txt") == "0.333 b.txt\n"


@pytest.mark.parametrize(("options", "lines"), [([], 5), (["--top", "1"], 1)])
def test_alike_lists_five_texts_or_as_many_as_top_says(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], options: list[str], lines: int
) -> None:
    write(tmp_path, {f"{letter}.txt": "fig" for letter in "abcdefg"})
    run(capsys, "index", str(tmp_path))
    expected = [f"1.000 {letter}.txt\n" for letter in "bcdef"][:lines]
    assert run(capsys, "alike", *options, str(tmp_path), "a.txt") == "".join(expected)


def test_alike_in_a_corpus_of_one_text_says_there_is_no_other(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {"a.txt": "fig"})
    run(capsys, "index", str(tmp_path))
    assert run(capsys, "alike", str(tmp_path), "a.txt") == "no other text\n"


@pytest.mark.parametrize(
    ("texts", "others"),
    [(NOTES, [{"name": "b.txt", "overlap": 0.333}]), ({"a.txt": "fig"}, [])],
)
def test_alike_json_prints_one_object_on_one_line(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    texts: dict[str, str],
    others: list[dict[str, object]],
) -> None:
    write(tmp_path, texts)
    run(capsys, "index", str(tmp_path))
    out = run(capsys, "alike", "--json", str(tmp_path), "a.txt")
    assert out.count("\n") == 1
    assert json.loads(out) == {"name": "a.txt", "alike": others}


def test_keywords_and_alike_leave_out_the_words_the_index_does(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {"a.txt": "ox ox bear heron", "b.txt": "ox bear crane"})
    ignored = ignore_file(tmp_path, "bear")
    run(capsys, "index", "--min-length", "4", "--ignore", ignored, str(tmp_path))
    assert run(capsys, "keywords", str(tmp_path)) == "a.txt: heron\nb.txt: crane\n"
    assert run(capsys, "alike", str(tmp_path), "a.txt") == "0.000 b.txt\n"


@pytest.mark.parametrize("command", [["keywords"], ["alike", "a.txt"]])
def test_a_top_under_1_is_a_usage_error(
    command: list[str], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    with pytest.raises(SystemExit) as stopped:
        main([command[0], "--top", "0", str(tmp_path), *command[1:]])
    assert stopped.value.code == 2
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("command", ["keywords", "alike"])
def test_a_name_the_index_does_not_have_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], command: str
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    assert main([command, str(tmp_path), "c.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "wordtally-corpus: no text named c.txt in the index\n"


REPORT = """\
# Corpus report: notes

2 texts, 5 words, 3 distinct

## Texts

| name | words | distinct | keywords |
| --- | --- | --- | --- |
| a.txt | 3 | 2 | cat, dog |
| b.txt | 2 | 2 | bird, dog |

## Most common words

| word | count | texts |
| --- | --- | --- |
| dog | 2 | 2 |
| cat | 2 | 1 |
| bird | 1 | 1 |

## Most alike

| first | second | overlap |
| --- | --- | --- |
| a.txt | b.txt | 0.333 |
"""


def test_the_installed_command_reports_a_folder_in_markdown(tmp_path: Path) -> None:
    write(tmp_path / "notes", NOTES)
    installed(tmp_path, "index", "notes")
    result = installed(tmp_path, "report", "notes")
    assert result.stdout == REPORT
    assert result.returncode == 0


def reported(
    capsys: pytest.CaptureFixture[str], folder: Path, texts: dict[str, str], *args: str
) -> str:
    """What `report` prints for `folder` once `texts` are in it and indexed."""
    write(folder, texts)
    run(capsys, "index", str(folder))
    return run(capsys, "report", str(folder), *args)


def test_report_out_writes_the_report_to_a_file_and_prints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    printed = reported(capsys, tmp_path / "notes", NOTES)
    out = tmp_path / "report.md"
    assert run(capsys, "report", str(tmp_path / "notes"), "--out", str(out)) == ""
    assert out.read_bytes() == printed.encode()


def test_report_out_writes_the_html_page_to_a_file_and_prints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    printed = reported(capsys, tmp_path / "notes", NOTES, "--format", "html")
    assert printed.startswith("<!DOCTYPE html>\n")
    out = tmp_path / "report.html"
    folder = str(tmp_path / "notes")
    assert run(capsys, "report", folder, "--format", "html", "--out", str(out)) == ""
    assert out.read_bytes() == printed.encode()


PAGE = """\
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Corpus report: a&amp;b</title>
</head>
<body>
<h1>Corpus report: a&amp;b</h1>
<p>2 texts, 5 words, 3 distinct</p>
<h2>Texts</h2>
<table>
<tr><th>name</th><th>words</th><th>distinct</th><th>keywords</th></tr>
<tr><td>&lt;a&gt;.txt</td><td>3</td><td>2</td><td>cat, dog</td></tr>
<tr><td>b.txt</td><td>2</td><td>2</td><td>bird, dog</td></tr>
</table>
<h2>Most common words</h2>
<table>
<tr><th>word</th><th>count</th><th>texts</th></tr>
<tr><td>dog</td><td>2</td><td>2</td></tr>
<tr><td>cat</td><td>2</td><td>1</td></tr>
<tr><td>bird</td><td>1</td><td>1</td></tr>
</table>
<h2>Most alike</h2>
<table>
<tr><th>first</th><th>second</th><th>overlap</th></tr>
<tr><td>&lt;a&gt;.txt</td><td>b.txt</td><td>0.333</td></tr>
</table>
</body>
</html>
"""


def test_report_in_html_is_one_page_with_the_names_escaped(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    held = {"<a>.txt": "cat cat dog", "b.txt": "dog bird"}
    assert reported(capsys, tmp_path / "a&b", held, "--format", "html") == PAGE


def test_report_of_one_text_says_there_are_fewer_than_two(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    printed = reported(capsys, tmp_path, {"a.txt": "cat"})
    assert printed.endswith("\n## Most alike\n\nFewer than two texts.\n")
    page = run(capsys, "report", str(tmp_path), "--format", "html")
    assert page.endswith("<h2>Most alike</h2>\n<p>Fewer than two texts.</p>\n</body>\n</html>\n")


def test_report_writes_a_bar_in_a_name_with_a_backslash(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    printed = reported(capsys, tmp_path, {"a|b.txt": "cat", "c.txt": "cat"})
    assert "\n| a\\|b.txt | 1 | 1 | cat |\n" in printed
    assert "\n| a\\|b.txt | c.txt | 1.000 |\n" in printed
    assert "a|b" not in printed


def section(printed: str, heading: str) -> list[str]:
    """The rows of the table under `heading` in a Markdown report."""
    lines = printed.split(f"## {heading}\n\n")[1].split("\n\n")[0].splitlines()
    return lines[2:]


def test_report_shows_the_ten_most_common_words(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    held = {"a.txt": "z z b c d e f g h i j k l", "b.txt": "m m", "c.txt": "m z"}
    held["b.txt"] += " y"
    held["c.txt"] += " y"
    assert section(reported(capsys, tmp_path, held), "Most common words") == [
        # Three each: z is in two texts, as m is, so the alphabet decides.
        "| m | 3 | 2 |",
        "| z | 3 | 2 |",
        "| y | 2 | 2 |",
        "| b | 1 | 1 |",
        "| c | 1 | 1 |",
        "| d | 1 | 1 |",
        "| e | 1 | 1 |",
        "| f | 1 | 1 |",
        "| g | 1 | 1 |",
        "| h | 1 | 1 |",
    ]


def test_report_shows_the_five_pairs_with_the_highest_overlap(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    held = {"d.txt": "cat dog", "c.txt": "cat", "b.txt": "cat", "a.txt": "cat dog"}
    assert section(reported(capsys, tmp_path, held), "Most alike") == [
        "| a.txt | d.txt | 1.000 |",
        "| b.txt | c.txt | 1.000 |",
        "| a.txt | b.txt | 0.500 |",
        "| a.txt | c.txt | 0.500 |",
        "| b.txt | d.txt | 0.500 |",
    ]


def test_report_of_a_text_without_a_word_says_so_as_keywords_does(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    printed = reported(capsys, tmp_path, {"a.txt": ""})
    assert section(printed, "Texts") == ["| a.txt | 0 | 0 | (no words) |"]


def test_report_names_the_folder_however_it_is_given(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    write(tmp_path / "notes", NOTES)
    monkeypatch.chdir(tmp_path / "notes")
    run(capsys, "index", ".")
    assert run(capsys, "report", ".") == REPORT


def test_report_out_that_cannot_be_written_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    out = str(tmp_path / "gone" / "report.md")
    assert main(["report", str(tmp_path), "--out", out]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"wordtally-corpus: can't write {out}: No such file or directory\n"


def takes_as_one(tmp_path: Path, stored: str, typed: str) -> bool:
    """Whether the file system finds a folder made as `stored` under `typed` too."""
    probe = tmp_path / "probe"
    (probe / stored).mkdir(parents=True)
    return (probe / typed).is_dir()


def headed(capsys: pytest.CaptureFixture[str], folder: str, name: str) -> list[str]:
    """What `report` prints for `folder`, in Markdown and in HTML, once seen to be headed `name`."""
    markdown = run(capsys, "report", folder)
    assert markdown.startswith(f"# Corpus report: {name}\n")
    page = run(capsys, "report", folder, "--format", "html")
    assert f"<title>Corpus report: {name}</title>" in page
    assert f"<h1>Corpus report: {name}</h1>" in page
    return [markdown, page]


def test_report_heads_a_folder_typed_in_another_case_with_the_stored_name(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    if not takes_as_one(tmp_path, "Notes", "notes"):
        pytest.skip("the file system keeps case apart")
    write(tmp_path / "Notes", NOTES)
    run(capsys, "index", str(tmp_path / "Notes"))
    stored = headed(capsys, str(tmp_path / "Notes"), "Notes")
    assert headed(capsys, str(tmp_path / "notes"), "Notes") == stored


@pytest.mark.parametrize("typed", ["link", "link/"])
def test_report_heads_a_link_to_a_folder_with_the_name_of_the_folder(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], typed: str
) -> None:
    write(tmp_path / "n", NOTES)
    (tmp_path / "link").symlink_to("n")
    run(capsys, "index", str(tmp_path / "n"))
    direct = headed(capsys, str(tmp_path / "n"), "n")
    assert headed(capsys, f"{tmp_path}/{typed}", "n") == direct


@pytest.mark.skipif(os.geteuid() == 0, reason="root can list any folder")
def test_report_is_written_when_the_folder_above_cannot_be_listed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = write(tmp_path / "above" / "notes", NOTES)
    run(capsys, "index", str(folder))
    (tmp_path / "above").chmod(0o111)
    try:
        assert run(capsys, "report", str(folder)) == REPORT
    finally:
        (tmp_path / "above").chmod(0o755)


@pytest.mark.parametrize("form", ["markdown", "html"])
def test_report_out_writes_the_same_through_a_link(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], form: str
) -> None:
    write(tmp_path / "n", NOTES)
    (tmp_path / "link").symlink_to("n")
    run(capsys, "index", str(tmp_path / "n"))
    for folder in ("link", "n"):
        out = str(tmp_path / f"{folder}.out")
        run(capsys, "report", str(tmp_path / folder), "--format", form, "--out", out)
    assert (tmp_path / "link.out").read_bytes() == (tmp_path / "n.out").read_bytes()


def test_report_names_the_folder_at_the_end_of_several_links(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path / "n", NOTES)
    # `a` comes before `n` in order, so a search beside `n` could meet it first.
    (tmp_path / "a").symlink_to("n")
    (tmp_path / "b").symlink_to("a")
    run(capsys, "index", str(tmp_path / "n"))
    for folder in ("a", "b", "n"):
        headed(capsys, str(tmp_path / folder), "n")


def test_report_heads_a_link_written_in_another_case_with_the_stored_name(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    if not takes_as_one(tmp_path, "Notes", "notes"):
        pytest.skip("the file system keeps case apart")
    write(tmp_path / "Notes", NOTES)
    (tmp_path / "A").symlink_to("notes")
    run(capsys, "index", str(tmp_path / "Notes"))
    headed(capsys, str(tmp_path / "A"), "Notes")


def test_report_heads_a_folder_typed_in_another_form_with_the_stored_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    if not takes_as_one(tmp_path, DECOMPOSED, COMPOSED):
        pytest.skip("the file system keeps the two forms apart")
    write(tmp_path / DECOMPOSED, NOTES)
    run(capsys, "index", str(tmp_path / DECOMPOSED))
    stored = headed(capsys, str(tmp_path / DECOMPOSED), DECOMPOSED)
    assert headed(capsys, str(tmp_path / COMPOSED), DECOMPOSED) == stored


def test_report_of_a_link_and_dots_names_the_folder_whose_index_is_read(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path / "far" / "n", {**NOTES, "sub/c.txt": "eel"})
    (tmp_path / "link").symlink_to("far/n/sub")
    run(capsys, "index", str(tmp_path / "far" / "n"))
    headed(capsys, f"{tmp_path}/link/..", "n")


def test_report_gives_folders_that_differ_in_case_each_its_own_name(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    if takes_as_one(tmp_path, "Notes", "notes"):
        pytest.skip("the file system ignores case")
    for name in ("Notes", "notes"):
        write(tmp_path / name, NOTES)
        run(capsys, "index", str(tmp_path / name))
    for name in ("Notes", "notes"):
        headed(capsys, str(tmp_path / name), name)


def test_report_of_a_link_to_a_folder_without_an_index_shows_it_as_typed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    write(tmp_path / "n", NOTES)
    (tmp_path / "link").symlink_to("n")
    monkeypatch.chdir(tmp_path)
    assert main(["report", "link"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "wordtally-corpus: no index in link; run: wordtally-corpus index link\n"
    )


def test_report_passes_over_a_neighbour_that_cannot_be_looked_at(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    if not takes_as_one(tmp_path, "Notes", "notes"):
        pytest.skip("the file system keeps case apart")
    write(tmp_path, {"A": ""})
    write(tmp_path / "Notes", NOTES)
    run(capsys, "index", str(tmp_path / "Notes"))
    listdir, lstat = os.listdir, Path.lstat

    def refused(path: Path) -> os.stat_result:
        # As for a file deleted since it was listed, or a mount that no longer answers.
        if path.name == "A":
            raise OSError("no answer")
        return lstat(path)

    # In order of name, so that the neighbour is met before the folder.
    monkeypatch.setattr(os, "listdir", lambda folder: sorted(listdir(folder)))
    monkeypatch.setattr(Path, "lstat", refused)
    headed(capsys, str(tmp_path / "notes"), "Notes")


@pytest.mark.parametrize("form", ["markdown", "html"])
def test_report_of_the_same_index_is_the_same_every_time(tmp_path: Path, form: str) -> None:
    write(tmp_path / "notes", {"a.txt": "cat dog bird", "b.txt": "bird dog cat", "c.txt": "eel"})
    installed(tmp_path, "index", "notes")
    # Separate runs, so that each has its own order of the words in a set.
    first, *others = [installed(tmp_path, "report", "notes", "--format", form) for _ in range(4)]
    assert first.returncode == 0
    assert [other.stdout for other in others] == [first.stdout] * 3


def test_report_leaves_out_the_words_the_index_does(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path / "notes", {"a.txt": "cat horse zebra", "b.txt": "horse ox"})
    ignored = ignore_file(tmp_path, "zebra\n")
    run(capsys, "index", str(tmp_path / "notes"), "--min-length", "4", "--ignore", ignored)
    printed = run(capsys, "report", str(tmp_path / "notes"))
    assert "\n2 texts, 2 words, 1 distinct\n" in printed
    assert section(printed, "Texts") == [
        "| a.txt | 1 | 1 | horse |",
        "| b.txt | 1 | 1 | horse |",
    ]
    assert section(printed, "Most common words") == ["| horse | 2 | 2 |"]
    assert section(printed, "Most alike") == ["| a.txt | b.txt | 1.000 |"]


def test_report_without_an_index_names_the_command_and_writes_no_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = write(tmp_path / "notes", NOTES)
    out = tmp_path / "report.md"
    assert main(["report", str(folder), "--out", str(out)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        f"wordtally-corpus: no index in {folder}; run: wordtally-corpus index {folder}\n"
    )
    assert not out.exists()


# `é` as one character, and as `e` with a separate accent, as macOS often stores it.
COMPOSED = "caf\u00e9"
DECOMPOSED = "cafe\u0301"


def test_keywords_finds_a_text_stored_with_a_separate_accent(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {f"{DECOMPOSED}.txt": "cat cat dog"})
    run(capsys, "index", str(tmp_path))
    asked = ("keywords", str(tmp_path), f"{COMPOSED}.txt")
    assert run(capsys, *asked) == f"{DECOMPOSED}.txt: cat, dog\n"
    assert run(capsys, *asked, "--weights") == f"{DECOMPOSED}.txt: cat (0.6667), dog (0.3333)\n"


@pytest.mark.parametrize("command", ["keywords", "alike"])
def test_a_text_stored_composed_is_found_by_the_name_typed_decomposed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], command: str
) -> None:
    write(tmp_path, {f"{COMPOSED}.txt": "cat cat dog", "a.txt": "cat cat dog"})
    run(capsys, "index", str(tmp_path))
    typed = run(capsys, command, str(tmp_path), f"{DECOMPOSED}.txt")
    assert typed == run(capsys, command, str(tmp_path), f"{COMPOSED}.txt")


def add_to_index(folder: Path, held: str, renamed: str) -> None:
    """Give the text `held` the name `renamed` in the index of `folder`, by hand.

    Some file systems, as that of macOS, can't keep two forms of one name as two files.
    """
    with closing(sqlite3.connect(folder / ".wordtally" / "index.db")) as db, db:
        db.execute("UPDATE texts SET name = ? WHERE name = ?", (renamed, held))


def test_each_form_of_a_name_answers_for_the_text_with_exactly_that_name(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {f"{DECOMPOSED}.txt": "cat", "other.txt": "dog"})
    run(capsys, "index", str(tmp_path))
    add_to_index(tmp_path, "other.txt", f"{COMPOSED}.txt")
    for name, word in ((f"{DECOMPOSED}.txt", "cat"), (f"{COMPOSED}.txt", "dog")):
        assert run(capsys, "keywords", str(tmp_path), name) == f"{name}: {word}\n"
        assert run(capsys, "alike", str(tmp_path), name).startswith("0.000 ")


def test_of_several_equivalent_names_the_first_in_order_of_name_is_taken(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Three ways to write one letter: the angstrom sign, `A` and a ring, and the letter whole.
    write(tmp_path, {"a.txt": "dog", "b.txt": "cat"})
    run(capsys, "index", str(tmp_path))
    add_to_index(tmp_path, "a.txt", "\u212b.txt")
    add_to_index(tmp_path, "b.txt", "A\u030a.txt")
    assert run(capsys, "keywords", str(tmp_path), "\u00c5.txt") == "A\u030a.txt: cat\n"


def test_alike_does_not_list_the_text_named_in_another_form(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {f"{DECOMPOSED}.txt": "cat cat dog", "a.txt": "cat cat dog"})
    run(capsys, "index", str(tmp_path))
    assert run(capsys, "alike", str(tmp_path), f"{COMPOSED}.txt") == "1.000 a.txt\n"


@pytest.mark.parametrize("command", ["keywords", "alike"])
def test_the_name_of_a_folder_is_found_in_another_form(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], command: str
) -> None:
    write(tmp_path, {f"{DECOMPOSED}/b.txt": "cat", "a.txt": "cat"})
    run(capsys, "index", str(tmp_path))
    typed = run(capsys, command, str(tmp_path), f"{COMPOSED}/b.txt")
    assert typed == run(capsys, command, str(tmp_path), f"{DECOMPOSED}/b.txt")


@pytest.mark.parametrize("command", ["keywords", "alike"])
def test_json_names_a_text_found_in_another_form_as_the_index_does(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], command: str
) -> None:
    write(tmp_path, {f"{DECOMPOSED}.txt": "cat", "a.txt": "cat"})
    run(capsys, "index", str(tmp_path))
    held = json.loads(run(capsys, command, str(tmp_path), f"{COMPOSED}.txt", "--json"))
    named = held["texts"][0] if command == "keywords" else held
    assert named["name"] == f"{DECOMPOSED}.txt"


@pytest.mark.parametrize("command", ["keywords", "alike"])
def test_a_name_without_the_accent_is_not_that_of_a_text_with_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], command: str
) -> None:
    write(tmp_path, {f"{COMPOSED}.txt": "cat"})
    run(capsys, "index", str(tmp_path))
    assert main([command, str(tmp_path), "cafe.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "wordtally-corpus: no text named cafe.txt in the index\n"


def run_with_a_link_put_in(
    root: Path,
    at: int | str,
    command: list[str],
    link: str | None,
    target: Path,
    make: str = "symlink",
) -> tuple[subprocess.CompletedProcess[str], bool]:
    """Run `command` on the folder `notes` in `root`, in a process that puts a link to `target`
    in the place of `link` in `.wordtally`, or of `.wordtally` itself for None, just before the
    `at`-th file operation Python reports, or before the one it reports as `at`. A real folder in
    that place is moved out of the way.

    `make` names the function of `os` that makes the link. The second value says whether the run
    got as far as that operation. The folder goes last in `command`, unless `notes` is in it.
    """
    argv = command if "notes" in command else [*command, "notes"]
    script = f"""
import os, sys
from wordtally.corpus.cli import main

seen = 0
busy = False

def hook(event, args):
    global seen, busy
    if busy or not (event in ("open", "sqlite3.connect") or event.startswith("os.")):
        return
    seen += 1
    if {at!r} in (seen, event):
        busy = True
        place = os.path.join("notes", ".wordtally", *filter(None, [{link!r}]))
        if os.path.isdir(place) and not os.path.islink(place):
            os.rename(place, "moved")
        elif os.path.lexists(place):
            os.unlink(place)
        os.{make}({str(target)!r}, place)
        open("put", "w").close()
        busy = False

sys.addaudithook(hook)
sys.exit(main({argv!r}))
"""
    result = subprocess.run(
        [sys.executable, "-c", script], cwd=root, capture_output=True, encoding="utf-8", check=False
    )
    return result, (root / "put").exists()


def put_at_every_operation(
    tmp_path: Path,
    command: list[str],
    link: str | None,
    prepare: Callable[[Path], Path],
    make: str = "symlink",
) -> Iterator[tuple[subprocess.CompletedProcess[str], Path, bytes | dict[str, bytes] | None]]:
    """`run_with_a_link_put_in` for every file operation of `command` in turn.

    `prepare` makes the folder `notes` in the empty folder it is given, and says what the link
    is to lead to. Each time: the run, that path, and what it held: the bytes of a file, those of
    each file of a folder, or None for nothing there.
    """
    for at in range(1, 100):
        root = tmp_path / str(at)
        target = prepare(root)
        before: bytes | dict[str, bytes] | None = None
        if target.is_dir():
            before = held(target)
        elif target.exists():
            before = target.read_bytes()
        result, put = run_with_a_link_put_in(root, at, command, link, target, make)
        yield result, target, before
        if not put:
            assert at > 1, "no link was put in place"
            return
    raise AssertionError("no run ended before its operation")


def test_index_writes_into_no_file_a_link_at_the_index_leads_to(tmp_path: Path) -> None:
    hard = write(tmp_path / "hard", {"notes/a.txt": "cat", "victim": ""})
    (hard / "notes" / ".wordtally").mkdir()
    (hard / "notes" / ".wordtally" / "index.db").hardlink_to(hard / "victim")
    main(["index", str(hard / "notes")])
    assert (hard / "victim").read_bytes() == b""

    # A link put there after the check: tried before each file operation in turn.
    def not_yet_indexed(root: Path) -> Path:
        write(root, {"notes/a.txt": "cat", "victim": ""})
        (root / "notes" / ".wordtally").mkdir()
        return root / "victim"

    for _, victim, _ in put_at_every_operation(tmp_path, ["index"], "index.db", not_yet_indexed):
        assert victim.read_bytes() == b"", f"put before operation {victim.parent.name}"


ALL_NEW = "indexed 2 texts: 2 new, 0 changed, 0 removed, 0 unchanged\n"


@pytest.mark.parametrize("options", [[], ["--full"]])
def test_index_copies_nothing_from_a_database_that_is_no_index(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], options: list[str]
) -> None:
    folder = write(tmp_path / "notes", NOTES)
    theirs = tmp_path / "theirs"
    another_program_s_database(theirs)
    before = theirs.read_bytes()
    index_file = folder / ".wordtally" / "index.db"
    index_file.parent.mkdir()
    index_file.hardlink_to(theirs)
    assert run(capsys, "index", *options, str(folder)) == ALL_NEW
    assert theirs.read_bytes() == before
    assert b"keep me" not in index_file.read_bytes()


def test_index_on_an_empty_index_file_counts_every_text_as_new(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES | {".wordtally/index.db": ""})
    assert run(capsys, "index", str(tmp_path)) == ALL_NEW


@pytest.mark.parametrize("command", [["list"], ["index", "--full"]])
def test_a_journal_is_not_played_back_into_the_file_a_hard_linked_index_leads_to(
    tmp_path: Path, command: list[str]
) -> None:
    folder = write(tmp_path / "notes", NOTES)
    main(["index", str(folder)])
    index_file = folder / ".wordtally" / "index.db"
    theirs = tmp_path / "theirs"
    theirs.write_bytes(index_file.read_bytes())
    leave_half_written(theirs)
    half_written = theirs.read_bytes()
    index_file.unlink()
    index_file.hardlink_to(theirs)
    theirs.with_name("theirs-journal").rename(index_file.with_name("index.db-journal"))
    # What `list` says of an index left half written is not decided.
    with suppress(sqlite3.DatabaseError):
        code = main([*command, str(folder)])
        assert command == ["list"] or code == 0
    assert theirs.read_bytes() == half_written


def empty_file(path: Path) -> None:
    path.write_bytes(b"")


def out_of_date(make_target: Callable[[Path], None]) -> Callable[[Path], Path]:
    """What prepares for `put_at_every_operation` a folder whose index is out of date and has
    files of an earlier run beside it, and a target made by `make_target`.
    """

    def prepare(root: Path) -> Path:
        folder = write(root / "notes", NOTES)
        main(["index", str(folder)])
        left = {".gitignore": "x", "index.db-journal": "left", "index.db.new": "left"}
        write(folder / ".wordtally", left)
        write(folder, {"a.txt": "fish"})
        make_target(root / "target")
        return root / "target"

    return prepare


@pytest.mark.parametrize("make_target", [nothing, empty_file, another_program_s_database])
@pytest.mark.parametrize("link", ["index.db", "index.db.new", "index.db-journal", ".gitignore"])
@pytest.mark.parametrize("command", [["index"], ["index", "--full"]])
def test_a_link_put_there_while_index_runs_is_not_followed(
    tmp_path: Path, command: list[str], link: str, make_target: Callable[[Path], None]
) -> None:
    refused = f"wordtally-corpus: notes/.wordtally/{link} is a link and is not followed\n"
    runs = put_at_every_operation(tmp_path, command, link, out_of_date(make_target))
    for result, target, before in runs:
        assert (target.read_bytes() if target.exists() else None) == before
        if result.returncode != 0:
            assert (result.returncode, result.stdout, result.stderr) == (1, "", refused)


@pytest.mark.parametrize("make_target", [empty_file, another_program_s_database])
@pytest.mark.parametrize("link", ["index.db", "index.db.new"])
@pytest.mark.parametrize("command", [["index"], ["index", "--full"]])
def test_a_hard_link_put_there_while_index_runs_is_not_written_through(
    tmp_path: Path, command: list[str], link: str, make_target: Callable[[Path], None]
) -> None:
    runs = put_at_every_operation(tmp_path, command, link, out_of_date(make_target), make="link")
    for _, target, before in runs:
        assert target.read_bytes() == before


@pytest.mark.parametrize("options", [[], ["--full"]])
def test_index_leaves_only_its_two_files_in_the_index_folder(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], options: list[str]
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    home = tmp_path / ".wordtally"
    left = ["index.db-journal", "index.db.new", "index.db.new-journal"]
    write(home, dict.fromkeys(left, "left"))
    run(capsys, "index", *options, str(tmp_path))
    assert sorted(path.name for path in home.iterdir()) == [".gitignore", "index.db"]


def test_index_keeps_the_permissions_the_index_was_given(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    index_file = tmp_path / ".wordtally" / "index.db"
    index_file.chmod(0o600)
    write(tmp_path, {"a.txt": "fish"})
    assert "1 changed" in run(capsys, "index", str(tmp_path))
    assert index_file.stat().st_mode & 0o777 == 0o600


def test_list_does_not_wait_on_a_pipe_in_the_place_of_the_index(tmp_path: Path) -> None:
    write(tmp_path / "notes", NOTES)
    (tmp_path / "notes" / ".wordtally").mkdir()
    os.mkfifo(tmp_path / "notes" / ".wordtally" / "index.db")
    command = Path(sys.executable).parent / "wordtally-corpus"
    result = subprocess.run(
        [command, "list", "notes"],
        cwd=tmp_path,
        capture_output=True,
        encoding="utf-8",
        check=False,
        timeout=10,
    )
    assert (result.returncode, result.stdout, result.stderr) == (
        1,
        "",
        "wordtally-corpus: no index in notes; run: wordtally-corpus index notes\n",
    )


def test_a_database_that_keeps_a_write_ahead_log_is_no_index_either(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = write(tmp_path / "notes", NOTES)
    theirs = tmp_path / "theirs"
    another_program_s_database(theirs)
    with closing(sqlite3.connect(theirs)) as db:
        db.execute("PRAGMA journal_mode = WAL")
    before = theirs.read_bytes()
    (folder / ".wordtally").mkdir()
    (folder / ".wordtally" / "index.db").hardlink_to(theirs)
    assert main(["list", str(folder)]) == 1
    assert "no index in" in capsys.readouterr().err
    assert run(capsys, "index", str(folder)) == ALL_NEW
    assert theirs.read_bytes() == before


def test_index_full_leaves_a_text_file_a_hard_linked_index_leads_to(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = write(tmp_path / "notes", NOTES)
    plain_text(tmp_path / "theirs")
    (folder / ".wordtally").mkdir()
    (folder / ".wordtally" / "index.db").hardlink_to(tmp_path / "theirs")
    assert run(capsys, "index", "--full", str(folder)) == ALL_NEW
    assert (tmp_path / "theirs").read_bytes() == b"keep me\n"


def test_a_copy_made_with_hard_links_is_read_and_then_given_an_index_of_its_own(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    copied = write(tmp_path / "copy", NOTES)
    run(capsys, "index", str(copied))
    listed = run(capsys, "list", str(copied))
    theirs = copied / ".wordtally" / "index.db"
    before = theirs.read_bytes()
    folder = write(tmp_path / "notes", NOTES)
    # The times of the texts are those of the copy's, as in a copy of a folder.
    for name in NOTES:
        os.utime(folder / name, ns=(0, (copied / name).stat().st_mtime_ns))
    (folder / ".wordtally").mkdir()
    (folder / ".wordtally" / "index.db").hardlink_to(theirs)
    assert run(capsys, "list", str(folder)) == listed
    write(folder, {"c.txt": "fish"})
    assert run(capsys, "index", str(folder)) == (
        "indexed 3 texts: 1 new, 0 changed, 0 removed, 2 unchanged\n"
    )
    assert "c.txt" in run(capsys, "list", str(folder))
    assert theirs.read_bytes() == before


def test_list_answers_for_its_own_folder_when_a_link_is_put_at_the_index(tmp_path: Path) -> None:
    other = write(tmp_path / "other", {"theirs.txt": "secret"})
    main(["index", str(other)])
    before = held(other / ".wordtally")

    def indexed(root: Path) -> Path:
        main(["index", str(write(root / "notes", NOTES))])
        return other / ".wordtally" / "index.db"

    for result, _, _ in put_at_every_operation(tmp_path, ["list"], "index.db", indexed):
        assert "theirs.txt" not in result.stdout
        if result.returncode != 0:
            assert (result.returncode, result.stdout, result.stderr) == (
                1,
                "",
                "wordtally-corpus: notes/.wordtally/index.db is a link and is not followed\n",
            )
        assert held(other / ".wordtally") == before


def test_an_index_run_killed_while_it_reads_has_not_touched_the_index(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    run(capsys, "index", str(tmp_path))
    listed = run(capsys, "list", str(tmp_path))
    index_file = tmp_path / ".wordtally" / "index.db"
    before = index_file.read_bytes()
    write(tmp_path, {"a.txt": "word\n" * 1_000_000, "b.txt": "changed"})
    kill_an_index_run_at("b.txt", tmp_path)
    assert index_file.read_bytes() == before
    assert not index_file.with_name("index.db-journal").exists()
    assert run(capsys, "list", str(tmp_path)) == listed


@pytest.mark.parametrize("options", [[], ["--full"]])
def test_index_refuses_a_link_put_at_the_index_folder_before_it_is_made(
    tmp_path: Path, options: list[str]
) -> None:
    write(tmp_path / "notes", {"a.txt": "cat"})
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    command = ["index", *options]
    result, put = run_with_a_link_put_in(tmp_path, "os.mkdir", command, None, elsewhere)
    assert put
    assert (result.returncode, result.stdout, result.stderr) == (
        1,
        "",
        "wordtally-corpus: notes/.wordtally is a link and is not followed\n",
    )
    assert list(elsewhere.iterdir()) == []


def test_list_finds_no_index_in_a_file_in_the_place_of_the_index_folder(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, {".wordtally": "keep me"})
    assert main(["list", str(tmp_path)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        f"wordtally-corpus: no index in {tmp_path}; run: wordtally-corpus index {tmp_path}\n"
    )
    assert (tmp_path / ".wordtally").read_text(encoding="utf-8") == "keep me"


LINKED_FOLDER = (1, "", "wordtally-corpus: notes/.wordtally is a link and is not followed\n")


@pytest.mark.parametrize("outside", ["empty", "indexed"])
@pytest.mark.parametrize("indexed", [False, True])
@pytest.mark.parametrize("command", [["index"], ["index", "--full"]])
def test_index_never_changes_the_folder_a_link_put_at_the_index_folder_leads_to(
    tmp_path: Path, command: list[str], indexed: bool, outside: str
) -> None:
    def prepare(root: Path) -> Path:
        folder = write(root / "notes", {"a.txt": "cat"})
        if indexed:
            main(["index", str(folder)])
            write(folder, {"a.txt": "fish"})
        if outside == "empty":
            (root / "elsewhere").mkdir()
            return root / "elsewhere"
        main(["index", str(write(root / "other", {"theirs.txt": "secret"}))])
        write(root / "other" / ".wordtally", {".gitignore": "theirs"})
        return root / "other" / ".wordtally"

    for result, target, before in put_at_every_operation(tmp_path, command, None, prepare):
        at = target.relative_to(tmp_path).parts[0]
        assert held(target) == before, f"put before operation {at}"
        if result.returncode != 0:
            assert (result.returncode, result.stdout, result.stderr) == LINKED_FOLDER


@pytest.mark.parametrize(
    "command",
    [
        ["status"],
        ["list"],
        ["search", "--context", "1", "notes", "cat"],
        ["keywords"],
        ["alike", "notes", "a.txt"],
        ["report"],
    ],
)
def test_a_command_never_answers_from_an_index_a_link_put_at_the_index_folder_leads_to(
    tmp_path: Path, command: list[str]
) -> None:
    def prepare(root: Path) -> Path:
        main(["index", str(write(root / "notes", NOTES))])
        theirs = {"a.txt": "cat secret", "theirs.txt": "secret cat"}
        main(["index", str(write(root / "other", theirs))])
        return root / "other" / ".wordtally"

    prepare(tmp_path / "control")
    argv = command if "notes" in command else [*command, "notes"]
    own = installed(tmp_path / "control", *argv)
    for result, target, before in put_at_every_operation(tmp_path, command, None, prepare):
        assert (result.returncode, result.stdout, result.stderr) in (
            (own.returncode, own.stdout, own.stderr),
            LINKED_FOLDER,
        )
        assert held(target) == before
