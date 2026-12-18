import json
from pathlib import Path

import pytest

from wordtally.cli import main

TEXT = "The cat sat. The cat ran!"


def _text(tmp_path: Path, text: str = TEXT) -> str:
    path = tmp_path / "note.txt"
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_json_prints_the_counts_as_one_object(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--json", _text(tmp_path)]) == 0
    assert json.loads(capsys.readouterr().out) == {"words": 6, "distinct": 4}


def test_json_with_top_lists_the_most_common_words(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--json", "--top", "4", _text(tmp_path)]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "words": 6,
        "distinct": 4,
        "top": [
            {"word": "cat", "count": 2},
            {"word": "the", "count": 2},
            {"word": "ran", "count": 1},
            {"word": "sat", "count": 1},
        ],
    }


def test_json_counts_leave_out_ignored_words(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ignore = tmp_path / "ignore.txt"
    ignore.write_text("the\n", encoding="utf-8")
    assert main(["--json", "--ignore", str(ignore), "--top", "1", _text(tmp_path)]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "words": 4,
        "distinct": 3,
        "top": [{"word": "cat", "count": 2}],
    }


def test_json_top_is_empty_when_every_word_is_left_out(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--json", "--top", "3", "--min-length", "9", _text(tmp_path)]) == 0
    assert json.loads(capsys.readouterr().out) == {"words": 0, "distinct": 0, "top": []}
