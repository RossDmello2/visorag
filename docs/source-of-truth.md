# Source of Truth

`VisoRAG_v8_Final (1).ipynb` is the authoritative project file for this release.

The package under `src/visorag/` exists to make that notebook usable by contributors, CI, FastAPI, and CLI workflows. It must preserve notebook behavior unless a change explicitly updates the notebook contract and the tests.

Notebook outputs are intentionally cleared before publication so public repository history does not include private uploaded document content, request IDs, or local runtime artifacts.

Excluded original workspace files are not part of this clean repository:

- `api_app.py`
- `streamlit_app.py`
- `visorag_core.py`
- `file.ipynb`
- `VisoRAG_v8_Final.ipynb`
- `README_STREAMLIT.md`
- `requirements.txt`
- `__pycache__/`

Those files were not used as implementation truth for this repo.
