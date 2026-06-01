# VisoRAG

Vision-first document RAG with ColQwen2, Qwen2.5-VL, Qdrant, and FastAPI for PDF/image question answering and field extraction.

[![CI](https://github.com/RossDmello2/visorag/actions/workflows/ci.yml/badge.svg)](https://github.com/RossDmello2/visorag/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

VisoRAG is a notebook-originated visual retrieval system for PDFs, DOCX files, and images. It renders documents to page images, embeds them with ColQwen2, stores each request in an in-memory Qdrant MaxSim collection, retrieves relevant pages, and answers with local Qwen2.5-VL inference. It is for developers and researchers who want a small, source-readable baseline for visual document question answering, field extraction, and multimodal RAG experiments.

## Preview

![Conceptual VisoRAG document retrieval flow](docs/assets/brand/hero.png)

The banner above is generated conceptual artwork, not an application screenshot. It illustrates the repository's real workflow: document pages move through visual retrieval, vector search, and local vision-language answer generation.

![Real FastAPI Swagger documentation for VisoRAG](docs/assets/screenshots/api-docs.png)

The API screenshot is captured from the local FastAPI `/docs` route. See [docs/SCREENSHOTS.md](docs/SCREENSHOTS.md) for capture details.

## Source of Truth

The authoritative implementation is [`VisoRAG_v8_Final (1).ipynb`](./VisoRAG_v8_Final%20%281%29.ipynb). This clean repository was built from that notebook only. Older sibling files from the original workspace are intentionally excluded because they were stale derived artifacts.

The Python package in `src/visorag/` is the contributor-friendly extraction of the notebook behavior. It must preserve the notebook contracts unless a documented migration updates both the notebook and tests.

## Features

- Vision-first document QA without OCR-first text extraction.
- PDF, DOCX, PNG, JPG, and JPEG input support.
- ColQwen2 page embedding and Qdrant in-memory multivector MaxSim retrieval.
- Local Qwen2.5-VL answer generation with deterministic generation settings.
- Flat JSON responses for extraction mode.
- FastAPI app factory and CLI for local serving and testing.
- CI-friendly tests that mock heavy GPU/model work.

## Tech Stack

| Layer | Technology |
| --- | --- |
| Language | Python 3.10+ |
| API | FastAPI, Uvicorn |
| CLI | `argparse`, HTTPX |
| Visual retrieval | ColQwen2 via `colpali-engine` |
| Vector store | Qdrant in-memory multivector collection |
| Answer generation | Local `Qwen/Qwen2.5-VL-3B-Instruct` |
| Document rendering | PyMuPDF, Pillow, LibreOffice for DOCX conversion |
| Tests and checks | Pytest, Ruff, notebook JSON/AST contract checks |

## Architecture

```mermaid
flowchart LR
    A["Upload PDF, DOCX, or image"] --> B["Validate request"]
    B --> C["Render pages as images"]
    C --> D["Embed pages with ColQwen2"]
    D --> E["Index in per-request in-memory Qdrant"]
    F["User query"] --> G["Embed query with ColQwen2"]
    G --> H["Retrieve top visual pages"]
    E --> H
    H --> I["Generate answer with local Qwen2.5-VL"]
    I --> J["Flat JSON extraction or answer response"]
```

Longer architecture notes live in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Quickstart

Clone the repository and install the lightweight development dependencies. This path verifies the package, API wrapper, notebook contract, and mocked tests without downloading GPU models:

```bash
git clone https://github.com/RossDmello2/visorag.git
cd visorag
python -m pip install -e ".[dev]"
python scripts/check_notebook_contract.py
python scripts/smoke_import.py
python -m pytest
```

For real GPU inference, install the GPU extra in a CUDA environment:

```bash
python -m pip install -e ".[gpu]"
```

The notebook was designed around a CUDA GPU runtime such as Google Colab T4. The local Qwen2.5-VL generation path is not CPU-ready. DOCX input also requires LibreOffice's `soffice` executable on `PATH`; PDF and image inputs do not need LibreOffice.

## API

Start the local API:

```bash
export VISORAG_API_TOKEN="change-me"
visorag serve --host 127.0.0.1 --port 8000
```

PowerShell:

```powershell
$env:VISORAG_API_TOKEN = "change-me"
python -m visorag serve --host 127.0.0.1 --port 8000
```

On Windows or any environment where the console script is not on `PATH`, use `python -m visorag`.

Health check:

```bash
visorag health --url http://127.0.0.1:8000
```

Submit a document:

```bash
visorag query \
  --url http://127.0.0.1:8000 \
  --token "$VISORAG_API_TOKEN" \
  --file /path/to/invoice.pdf \
  --query "Extract total due and sales tax and invoice number" \
  --query-type extraction \
  --top-k 5
```

FastAPI routes:

- `GET /` returns service metadata.
- `GET /health` returns model-load flags and device info.
- `POST /query` accepts multipart `file` plus `query`, `query_type`, `document_type`, and `top_k`.

More request and response details are in [docs/API_REFERENCE.md](docs/API_REFERENCE.md).

## Response Contract

Extraction mode returns flat JSON:

```json
{
  "total_due": 6610.95,
  "invoice_number": "BPXIN-00550"
}
```

Factual and summary modes return:

```json
{
  "answer": "The total due is 6610.95."
}
```

Errors return:

```json
{
  "request_id": "uuid",
  "error": "invalid_top_k",
  "detail": "top_k must be between 1 and 20."
}
```

## Configuration

Copy `.env.example` and set local values as needed. Important variables:

- `VISORAG_API_TOKEN`: bearer token for `POST /query`.
- `VISORAG_DEVICE`: expected to be `cuda` for real Qwen2.5-VL inference.
- `VISORAG_REQUESTS_DIR`: temporary per-request working directory.
- `VISORAG_QWEN_MAX_PIXELS`: reduce this if a T4 runtime runs out of VRAM.

See [docs/GETTING_STARTED.md](docs/GETTING_STARTED.md) for a beginner setup path and [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) for common runtime failures.

## Development

The package is organized by feature:

- `src/visorag/features/document_ingestion.py`
- `src/visorag/features/visual_retrieval.py`
- `src/visorag/features/answer_generation.py`
- `src/visorag/pipeline.py`
- `src/visorag/api/app.py`

See [docs/feature-extension.md](docs/feature-extension.md) before adding new behavior.

## Project Structure

```text
.
|-- VisoRAG_v8_Final (1).ipynb   # authoritative notebook provenance
|-- src/visorag/                 # import-safe package extraction
|-- tests/                       # mocked unit/API/notebook contract tests
|-- scripts/                     # static notebook and import smoke checks
|-- docs/                        # architecture, API, deployment, and operations notes
|-- docs/assets/                 # README visuals and captured API screenshots
`-- .github/                     # CI, issue templates, PR template, Dependabot
```

## Testing

```bash
python scripts/check_notebook_contract.py
python scripts/smoke_import.py
python -m ruff format --check .
python -m ruff check .
python -m pytest
```

Real model inference is intentionally outside the default CI path because it requires CUDA, model downloads, and enough GPU memory.

## Deployment

VisoRAG is easiest to run as a long-running Python service on a GPU machine or notebook runtime. Do not expose the FastAPI server directly to the internet without a gateway, TLS, restricted CORS, and a strong bearer token. See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Security

Do not upload private documents to public issues, logs, or CI artifacts. The local API uses bearer-token auth but enables permissive CORS for notebook compatibility. See [SECURITY.md](SECURITY.md) and [docs/security-model.md](docs/security-model.md).

## Support

Use [SUPPORT.md](SUPPORT.md) for safe support requests and [SECURITY.md](SECURITY.md) for vulnerability reporting.

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/feature-extension.md](docs/feature-extension.md) before opening a pull request. Behavior changes must preserve the notebook contract or document the migration.

## Citation

Use [CITATION.cff](CITATION.cff) for software citation metadata. VisoRAG builds on ColQwen2, Qwen2.5-VL, Qdrant, PyMuPDF, FastAPI, and the Python scientific/ML ecosystem; retain upstream license notices when redistributing.

See [docs/THIRD_PARTY_NOTICES.md](docs/THIRD_PARTY_NOTICES.md) for dependency notice guidance.

## Current Status

`READY WITH GAPS`: the source package, docs, CI checks, notebook contract, import smoke, mocked tests, local FastAPI health endpoint, and API docs rendering have been verified. Real GPU inference with ColQwen2 and Qwen2.5-VL is documented but not verified in CI, and internet-facing deployment requires additional hardening.

## License

MIT. See [LICENSE](LICENSE).
