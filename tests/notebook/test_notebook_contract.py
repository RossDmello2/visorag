from __future__ import annotations

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NOTEBOOK = ROOT / "VisoRAG_v8_Final (1).ipynb"
FORBIDDEN_ROOT_FILES = {
    "api_app.py",
    "streamlit_app.py",
    "visorag_core.py",
    "file.ipynb",
    "VisoRAG_v8_Final.ipynb",
    "README_STREAMLIT.md",
    "requirements.txt",
    "__pycache__",
}


def _notebook() -> dict:
    return json.loads(NOTEBOOK.read_text(encoding="utf-8"))


def _source() -> str:
    nb = _notebook()
    return "\n".join("".join(cell.get("source", [])) for cell in nb["cells"])


def test_authoritative_notebook_exists_and_has_expected_shape() -> None:
    nb = _notebook()
    assert len(nb["cells"]) == 19
    assert sum(1 for cell in nb["cells"] if cell.get("cell_type") == "code") == 18


def test_code_cells_parse_without_execution() -> None:
    for index, cell in enumerate(_notebook()["cells"]):
        if cell.get("cell_type") == "code":
            ast.parse("".join(cell.get("source", [])), filename=f"cell-{index}")


def test_notebook_has_no_stored_error_outputs() -> None:
    for cell in _notebook()["cells"]:
        for output in cell.get("outputs", []):
            assert output.get("output_type") != "error"


def test_notebook_runtime_contract_markers() -> None:
    source = _source()
    required_markers = [
        "def process_request(",
        "def generate_answer(",
        "Qwen/Qwen2.5-VL-3B-Instruct",
        'QdrantClient(":memory:")',
        '@app.get("/health")',
        '@app.post("/query")',
        "eos_token_id=[151645, 151643]",
        "do_sample=False",
        "bitsandbytes>=0.43.0",
        "qwen-vl-utils>=0.0.8",
        "accelerate>=0.26.0",
    ]
    for marker in required_markers:
        assert marker in source


def test_stale_sibling_files_are_not_in_clean_repo_root() -> None:
    present = {path.name for path in ROOT.iterdir()}
    assert not (present & FORBIDDEN_ROOT_FILES)
