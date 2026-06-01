# Productionization Summary

The clean open-source repository is rooted at `visorag-open-source/` and imports only `VisoRAG_v8_Final (1).ipynb` from the original workspace.

Added surfaces:

- Python package under `src/visorag/`.
- FastAPI app factory and CLI.
- Unit and notebook contract tests.
- GitHub CI, issue templates, PR template, and Dependabot.
- README, MIT license, citation, contribution guide, security policy, code of conduct, changelog, and architecture docs.

Preserved contracts:

- `process_request(file_bytes, filename, query, document_type, query_type, top_k)`.
- Flat JSON extraction responses.
- `{"answer": "..."}` factual/summary responses.
- Bearer-protected `POST /query`.
- In-memory Qdrant MaxSim retrieval shape.
- Qwen2.5-VL deterministic local generation settings.
