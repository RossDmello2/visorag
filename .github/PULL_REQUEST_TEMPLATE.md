## Summary

Describe the change and why it is needed.

## Checklist

- [ ] I treated `VisoRAG_v8_Final (1).ipynb` as the source of truth.
- [ ] I did not reintroduce stale derived files at the repo root.
- [ ] `python scripts/check_notebook_contract.py` passes.
- [ ] `python scripts/smoke_import.py` passes.
- [ ] `python -m pytest` passes.
- [ ] The package import path does not load GPU models.
- [ ] Security-sensitive behavior is documented.
