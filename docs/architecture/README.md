# Architecture

VisoRAG has two public shapes:

- The authoritative notebook: `VisoRAG_v8_Final (1).ipynb`.
- The import-safe package: `src/visorag/`.

## Runtime Flow

1. Validate file bytes, filename, query, document type, query type, and `top_k`.
2. Save upload bytes to a UUID request directory.
3. Render the document to RGB page images and page JPEGs.
4. Embed page images with ColQwen2.
5. Create a per-request in-memory Qdrant collection named `visorag_pages`.
6. Embed the query with ColQwen2.
7. Retrieve top pages with multivector MaxSim.
8. Generate an answer with local Qwen2.5-VL.
9. Return flat JSON for extraction or `{"answer": "..."}` for factual/summary.
10. Delete the request directory and clear CUDA cache when available.

## Package Boundaries

- `config.py`: environment-backed defaults.
- `pipeline.py`: notebook-compatible orchestration.
- `features/document_ingestion.py`: rendering and conversion.
- `features/visual_retrieval.py`: retrieval model and Qdrant.
- `features/answer_generation.py`: local Qwen2.5-VL inference.
- `api/app.py`: FastAPI app factory.
- `cli.py`: local operator commands.

## Non-Goals

- No hosted multi-user auth system.
- No persistent vector database by default.
- No CPU fallback for real Qwen2.5-VL generation.
- No Streamlit UI in the first clean open-source release.
