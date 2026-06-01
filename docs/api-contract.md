# API Contract

The FastAPI surface mirrors the notebook's local API.

## Routes

- `GET /`: service metadata.
- `GET /health`: status, model-load flags, device, and Qwen model ID.
- `POST /query`: bearer-protected document QA endpoint.

## POST /query

Multipart fields:

- `file`: uploaded PDF, DOCX, PNG, JPG, or JPEG.
- `query`: user question or extraction instruction.
- `query_type`: `factual`, `summary`, or `extraction`.
- `document_type`: optional explicit document type; defaults to file extension in the API.
- `top_k`: integer from `1` to `20`.

## Responses

Extraction mode returns flat JSON with no `answer` wrapper.

Factual and summary modes return:

```json
{"answer": "string"}
```

API validation and auth errors return:

```json
{"error": "code", "detail": "message"}
```

Pipeline errors return:

```json
{"request_id": "uuid", "error": "code", "detail": "message"}
```

The package-level `process_request()` returns the same object and includes internal `__status__` so the API layer can map HTTP status codes.
