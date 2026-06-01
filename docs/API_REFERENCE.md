# API Reference

The FastAPI app is created by `visorag.api.app:create_app`.

## Authentication

`POST /query` requires a bearer token matching `VISORAG_API_TOKEN`.

```http
Authorization: Bearer change-me
```

## GET /

Returns service metadata.

## GET /health

Returns:

```json
{
  "status": "ok",
  "retrieval_model_loaded": false,
  "vl_model_loaded": false,
  "device": "cpu",
  "vl_model": "Qwen/Qwen2.5-VL-3B-Instruct"
}
```

Model flags are `false` until the lazy-loading model paths have been used.

## POST /query

Multipart form fields:

| Field | Required | Notes |
| --- | --- | --- |
| `file` | Yes | PDF, DOCX, PNG, JPG, or JPEG |
| `query` | Yes | User question or extraction instruction |
| `query_type` | No | `factual`, `summary`, or `extraction`; defaults to `factual` |
| `document_type` | No | Defaults to the uploaded file extension in the API |
| `top_k` | No | Integer from `1` to `20`; defaults to `5` |

Example:

```bash
curl -X POST "http://127.0.0.1:8000/query" \
  -H "Authorization: Bearer $VISORAG_API_TOKEN" \
  -F "file=@/path/to/document.pdf" \
  -F "query=What is the invoice total?" \
  -F "query_type=factual" \
  -F "top_k=5"
```

Factual and summary responses:

```json
{"answer": "The total due is 6610.95."}
```

Extraction responses are flat JSON:

```json
{
  "invoice_number": "BPXIN-00550",
  "total_due": 6610.95
}
```

Errors:

```json
{
  "request_id": "uuid",
  "error": "invalid_top_k",
  "detail": "top_k must be between 1 and 20."
}
```
