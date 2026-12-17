import subprocess
import sys
from pathlib import Path

import pytest

from wordtally.sentences import main


def test_main_prints_the_count_and_returns_zero(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = tmp_path / "note.txt"
    text.write_text("One. Two! Three?", encoding="utf-8")
    assert main([str(text)]) == 0
    assert capsys.readouterr().out == "3 sentences\n"


def test_module_run_prints_the_count(tmp_path: Path) -> None:
    text = tmp_path / "note.txt"
    text.write_text("One. Two! Three?", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "wordtally.sentences", str(text)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout == "3 sentences\n"
