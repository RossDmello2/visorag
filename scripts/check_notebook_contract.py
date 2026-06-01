"""Static notebook contract checks for CI."""

from __future__ import annotations

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "VisoRAG_v8_Final (1).ipynb"


def main() -> int:
    nb = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    if len(nb.get("cells", [])) != 19:
        raise SystemExit("Expected the authoritative notebook to contain 19 cells.")

    for index, cell in enumerate(nb.get("cells", [])):
        if cell.get("cell_type") != "code":
            continue
        ast.parse("".join(cell.get("source", [])), filename=f"cell-{index}")
        for output in cell.get("outputs", []):
            if output.get("output_type") == "error":
                raise SystemExit(f"Notebook cell {index} contains a stored error output.")

    source = "\n".join("".join(cell.get("source", [])) for cell in nb["cells"])
    for marker in (
        "def process_request(",
        "def generate_answer(",
        '@app.post("/query")',
        'QdrantClient(":memory:")',
        "Qwen/Qwen2.5-VL-3B-Instruct",
    ):
        if marker not in source:
            raise SystemExit(f"Missing notebook contract marker: {marker}")

    forbidden = {
        "api_app.py",
        "streamlit_app.py",
        "visorag_core.py",
        "file.ipynb",
        "VisoRAG_v8_Final.ipynb",
        "README_STREAMLIT.md",
        "requirements.txt",
        "__pycache__",
    }
    present = {path.name for path in ROOT.iterdir()}
    stale = present & forbidden
    if stale:
        raise SystemExit(f"Stale derived files must not be in the clean repo root: {sorted(stale)}")

    print("Notebook contract checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
