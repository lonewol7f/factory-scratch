from pathlib import Path

import pytest

from wordtally.page import main


def _page_at(tmp_path: Path, text: str, name: str = "essay.txt") -> tuple[Path, str]:
    source = tmp_path / name
    source.write_text(text, encoding="utf-8")
    out = tmp_path / "out.html"
    assert main([str(source), str(out)]) == 0
    return out, out.read_text(encoding="utf-8")


def _page(tmp_path: Path, text: str, name: str = "essay.txt") -> str:
    return _page_at(tmp_path, text, name)[1]


def test_page_holds_name_and_numbers_and_prints_wrote(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out, html = _page_at(tmp_path, "The cat sat on the mat.", "cat.txt")
    assert "cat.txt" in html
    for number in ("6", "5", "1", "116.1"):
        assert f">{number}<" in html
    assert capsys.readouterr().out == f"wrote {out}\n"


def test_numbers_put_each_label_before_its_value(tmp_path: Path) -> None:
    html = _page(tmp_path, "The cat sat on the mat.")
    assert "<div><dt>words</dt><dd>6</dd></div>" in html
    assert "<div><dt>reading ease</dt><dd>116.1</dd></div>" in html


def test_text_without_words_has_no_empty_common_list(tmp_path: Path) -> None:
    html = _page(tmp_path, "")
    assert "Most common words" not in html
    assert '<dl class="common">' not in html
    assert "No words." in html


def test_page_lists_ten_most_common_words_with_counts(tmp_path: Path) -> None:
    text = " ".join(f"w{i} " * (20 - i) for i in range(12))
    html = _page(tmp_path, text)
    assert "<dt>w0</dt><dd>20</dd>" in html
    assert "<dt>w9</dt><dd>11</dd>" in html
    assert "w10" not in html


def test_page_lists_fewer_words_when_text_has_fewer(tmp_path: Path) -> None:
    html = _page(tmp_path, "a b a")
    common = html.split('<dl class="common">')[1]
    assert common.count("<dt>") == 2


def test_page_has_no_script_no_http_and_inline_styles(tmp_path: Path) -> None:
    html = _page(tmp_path, "Hello there.")
    assert "<script" not in html
    assert "http" not in html
    assert "<style>" in html
    assert "<link" not in html


def test_page_styles_follow_visual_direction(tmp_path: Path) -> None:
    html = _page(tmp_path, "Hello there.")
    assert "Georgia" in html
    assert '<meta name="viewport"' in html
    assert "@media print" in html
    assert "gradient" not in html
    assert "shadow" not in html


def test_file_name_is_escaped(tmp_path: Path) -> None:
    html = _page(tmp_path, "Hello.", name="a<b&c.txt")
    assert "a&lt;b&amp;c.txt" in html
    assert "a<b&c" not in html


def test_text_without_words_shows_na(tmp_path: Path) -> None:
    assert ">n/a<" in _page(tmp_path, "")


def test_not_utf8_prints_error_and_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "bad.txt"
    source.write_bytes(b"\xff\xfe\x00bad")
    out = tmp_path / "out.html"
    assert main([str(source), str(out)]) == 1
    assert capsys.readouterr().err == f"page: {source} is not UTF-8 text\n"
    assert not out.exists()
