import json
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
NOTEBOOK = ROOT / "notebooks" / "corpus-tour.ipynb"


def _cells(kind: str) -> list[dict[str, Any]]:
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    return [c for c in notebook["cells"] if c["cell_type"] == kind]


def _source(cell: dict[str, Any]) -> str:
    return "".join(cell["source"])


def test_code_cells_run_in_order_without_raising(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(ROOT)
    namespace: dict[str, Any] = {"__name__": "__notebook__"}
    for i, cell in enumerate(_cells("code")):
        exec(compile(_source(cell), f"<cell {i}>", "exec"), namespace)
    shown = capsys.readouterr().out
    for name in ("garden.txt", "harbour.txt", "library.txt"):
        assert name in shown


def test_notebook_loads_the_corpus_and_shows_every_pair(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    code = "\n".join(_source(c) for c in _cells("code"))
    assert "load_corpus" in code
    assert "examples/corpus" in code
    monkeypatch.chdir(ROOT)
    exec(compile(code, "<notebook>", "exec"), {"__name__": "__notebook__"})
    shown = capsys.readouterr().out
    for pair in (
        ("garden.txt", "harbour.txt"),
        ("garden.txt", "library.txt"),
        ("harbour.txt", "library.txt"),
    ):
        assert any(pair[0] in line and pair[1] in line for line in shown.splitlines())


def test_a_markdown_cell_explains_the_type_token_ratio() -> None:
    texts = [_source(c).lower() for c in _cells("markdown")]
    assert any("type-token ratio" in t for t in texts)


def test_code_cells_are_committed_without_outputs() -> None:
    cells = _cells("code")
    assert cells
    for cell in cells:
        assert cell["outputs"] == []
        assert cell["execution_count"] is None
