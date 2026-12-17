from pathlib import Path

import pytest

from wordtally.text import TextError, read_text


def test_read_text_returns_the_text_without_a_byte_order_mark(tmp_path: Path) -> None:
    plain = tmp_path / "plain.txt"
    plain.write_bytes("héllo wörld".encode())
    marked = tmp_path / "marked.txt"
    marked.write_bytes(b"\xef\xbb\xbf" + "héllo wörld".encode())
    assert read_text(plain) == "héllo wörld"
    assert read_text(marked) == "héllo wörld"


def test_read_text_rejects_a_file_that_is_not_utf8(tmp_path: Path) -> None:
    path = tmp_path / "latin.txt"
    path.write_bytes(b"caf\xe9")
    with pytest.raises(TextError) as info:
        read_text(path)
    assert str(info.value) == f"{path} is not UTF-8 text"


def test_read_text_reports_a_missing_file(tmp_path: Path) -> None:
    path = tmp_path / "missing.txt"
    with pytest.raises(TextError) as info:
        read_text(path)
    assert str(info.value) == f"can't read {path}: No such file or directory"
