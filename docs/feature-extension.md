# Feature Extension Guide

Add new behavior by feature area, not by expanding one large pipeline file.

## Feature Areas

- `document_ingestion`: file validation, rendering, conversion, page JPEG creation.
- `visual_retrieval`: ColQwen2 loading, embeddings, Qdrant indexing, MaxSim retrieval.
- `answer_generation`: Qwen2.5-VL loading, prompt construction, deterministic generation.
- `api`: FastAPI request validation and HTTP response handling.
- `pipeline`: orchestration and notebook-compatible response contracts.

## Rules

- Preserve `process_request(file_bytes, filename, query, document_type, query_type, top_k)`.
- Keep model loading lazy; imports must not allocate CUDA memory.
- Keep extraction responses flat.
- Keep factual and summary responses wrapped as `{"answer": "..."}`.
- Keep top-k validation at `1..20` unless the notebook and tests are updated.
- Do not reintroduce stale root files as canonical implementation.

## Adding a Feature

1. Add the feature in the closest module under `src/visorag/features/`.
2. Add or update a small protocol in `src/visorag/contracts.py` if another component needs to call it.
3. Add unit tests with mocks for GPU-heavy paths.
4. Update `docs/api-contract.md` if public behavior changes.
5. Update the authoritative notebook or document why the package behavior intentionally diverges.
