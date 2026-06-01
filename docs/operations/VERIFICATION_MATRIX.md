# Verification Matrix

| Area | Check | Expected |
| --- | --- | --- |
| Notebook | `python scripts/check_notebook_contract.py` | 19 cells, no stored errors, required runtime markers present |
| Import | `python scripts/smoke_import.py` | imports package without loading models |
| Unit tests | `python -m pytest` | validation/API contracts pass with mocked runtime |
| Lint | `python -m ruff check .` | no lint errors |
| Format | `python -m ruff format --check .` | no formatting drift |
| GPU runtime | manual `pytest -m gpu` | deferred to CUDA/self-hosted runtime |
