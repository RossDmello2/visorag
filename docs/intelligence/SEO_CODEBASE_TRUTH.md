# SEO Codebase Truth Layer

This is a targeted, read-only codebase-intelligence artifact for the naming/SEO pass. It is not a full deployment-readiness sweep.

## Resolved Scope

- Project root: `C:\Users\rossd\Dropbox\PC\Downloads\codexcli\visorag-open-source`
- Output directory for this pass: `docs/intelligence/`
- Artifact budget used: compact, SEO-specific
- Target platforms: not evaluated in full; deployment docs remain cautionary
- Core-code edit policy: no runtime source, tests, package metadata, or notebook code edits

## Source-Backed Facts

| Claim | Evidence |
| --- | --- |
| The project is a visual document RAG system for PDF, DOCX, PNG, JPG, and JPEG. | `README.md:3`, `src/visorag/config.py:9` |
| The notebook is the authoritative implementation. | `README.md:52`, `docs/source-of-truth.md:3` |
| The package is an extraction that must preserve notebook behavior. | `README.md:54`, `docs/source-of-truth.md:5` |
| FastAPI routes are `/`, `/health`, and `/query`. | `src/visorag/api/app.py:89`, `src/visorag/api/app.py:99`, `src/visorag/api/app.py:109` |
| CLI commands are `serve`, `health`, and `query`. | `src/visorag/cli.py:55` |
| Retrieval uses ColQwen2 and in-memory Qdrant. | `src/visorag/features/visual_retrieval.py:26`, `src/visorag/features/visual_retrieval.py:67` |
| Answer generation uses local Qwen2.5-VL. | `src/visorag/features/answer_generation.py:60` |
| Package imports are intended to be lazy. | `src/visorag/__init__.py:1` |
| Real inference requires GPU dependencies and CUDA. | `README.md:35`, `docs/GETTING_STARTED.md:16` |
| DOCX conversion requires LibreOffice or `soffice`. | `src/visorag/features/document_ingestion.py:60` |
| Query handling is serialized in process. | `src/visorag/api/app.py:20`, `src/visorag/api/app.py:173` |
| Default upload limit is 25 MB. | `src/visorag/config.py:60` |
| Default max pages is 200. | `src/visorag/config.py:56` |
| The clean release has no custom web frontend. | `docs/SCREENSHOTS.md:3` |

## Claims To Avoid

- Do not claim CPU-ready inference.
- Do not claim production-ready internet deployment.
- Do not claim persistent vector storage.
- Do not claim multi-user auth.
- Do not claim real GPU inference is covered by CI.
- Do not claim a custom web app UI is included.
- Do not claim Gemini or Groq is the current runtime path.

## Public Identity Constraints

The honest identity is "source-readable visual document QA/RAG baseline" rather than "production platform." The strongest searchable stack terms are:

- `visual document QA`
- `vision RAG`
- `multimodal RAG`
- `ColQwen2`
- `Qwen2.5-VL`
- `Qdrant`
- `FastAPI`
- `PDF/image field extraction`

## Completion Notes

Writes were limited to documentation/assets. Runtime source files, tests, package metadata, notebook code, CI runtime behavior, and deployment configs were not edited.
