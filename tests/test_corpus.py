from pathlib import Path

import pytest

from wordtally.corpus import Document, load_corpus, main, overlap


def test_load_corpus_reads_text_files_in_name_order_and_skips_the_rest(tmp_path: Path) -> None:
    (tmp_path / "b.txt").write_text("Two words", encoding="utf-8")
    (tmp_path / "a.txt").write_text("one", encoding="utf-8")
    (tmp_path / "notes.md").write_text("skipped", encoding="utf-8")
    (tmp_path / "sub.txt").mkdir()
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "c.txt").write_text("nested", encoding="utf-8")
    documents = load_corpus(tmp_path)
    assert [(d.name, d.words) for d in documents] == [
        ("a.txt", ["one"]),
        ("b.txt", ["two", "words"]),
    ]


def test_main_prints_an_aligned_table_and_the_most_alike_pair(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "a.txt").write_text("a b c", encoding="utf-8")
    (tmp_path / "b.txt").write_text("b c d", encoding="utf-8")
    (tmp_path / "long-name.txt").write_text("x x", encoding="utf-8")
    assert main([str(tmp_path)]) == 0
    assert capsys.readouterr().out == (
        "name           words  distinct    ttr  mean length\n"
        "a.txt              3         3  1.000         1.00\n"
        "b.txt              3         3  1.000         1.00\n"
        "long-name.txt      2         1  0.500         1.00\n"
        "most alike: a.txt and b.txt (0.500)\n"
    )


def test_a_document_with_no_words_has_zero_ratio_and_mean_length() -> None:
    empty = Document("e", [])
    assert (empty.distinct, empty.ttr, empty.mean_length) == (0, 0, 0)
    full = Document("f", ["a", "a", "bb"])
    assert (full.distinct, full.ttr, full.mean_length) == (2, 0.667, 1.33)


def test_overlap_is_the_jaccard_index_of_distinct_words() -> None:
    assert overlap(Document("a", ["a", "b", "c"]), Document("b", ["b", "c", "d"])) == 0.5
    assert overlap(Document("a", []), Document("b", [])) == 0


def test_a_folder_with_no_text_files_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "notes.md").write_text("skipped", encoding="utf-8")
    assert main([str(tmp_path)]) == 1
    assert capsys.readouterr().out == f"no texts in {tmp_path}\n"


def test_examples_corpus_has_three_texts_and_prints_a_table(
    capsys: pytest.CaptureFixture[str],
) -> None:
    folder = Path(__file__).parent.parent / "examples" / "corpus"
    assert len(load_corpus(folder)) >= 3
    assert main([str(folder)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].split() == ["name", "words", "distinct", "ttr", "mean", "length"]
    assert len({len(line) for line in lines[:-1]}) == 1
    assert lines[-1].startswith("most alike: ")


def test_a_tie_for_most_alike_goes_to_the_pair_first_alphabetically(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    for name in ("a", "b", "c"):
        (tmp_path / f"{name}.txt").write_text("same words", encoding="utf-8")
    assert main([str(tmp_path)]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "most alike: a.txt and b.txt (1.000)"


def test_a_single_text_prints_its_row_and_no_most_alike_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "only.txt").write_text("one two", encoding="utf-8")
    assert main([str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "only.txt" in out
    assert "most alike" not in out


def test_csv_writes_the_table_with_a_header_row(tmp_path: Path) -> None:
    folder = tmp_path / "texts"
    folder.mkdir()
    (folder / "a.txt").write_text("a b c", encoding="utf-8")
    (folder / "b.txt").write_text("b c d", encoding="utf-8")
    out = tmp_path / "out.csv"
    assert main([str(folder), "--csv", str(out)]) == 0
    assert out.read_text(encoding="utf-8").splitlines() == [
        "name,words,distinct,ttr,mean length",
        "a.txt,3,3,1.000,1.00",
        "b.txt,3,3,1.000,1.00",
    ]


def test_a_text_that_is_not_utf8_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "a.txt").write_text("fine", encoding="utf-8")
    bad = tmp_path / "b.txt"
    bad.write_bytes(b"\xff\xfe\x00bad")
    assert main([str(tmp_path)]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"corpus: {bad} is not UTF-8 text\n"
    assert captured.out == ""
