import json
import os
import sqlite3
import subprocess
import sys
from contextlib import closing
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


@pytest.mark.parametrize("command", ["index", "list", "status"])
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


def test_status_without_an_index_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, NOTES)
    assert main(["status", str(tmp_path)]) == 1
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
    for command in ("list", "status", "index"):
        assert main([command, str(tmp_path)]) == 1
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
