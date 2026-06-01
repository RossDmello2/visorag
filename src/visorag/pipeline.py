"""Notebook-compatible VisoRAG request pipeline."""

from __future__ import annotations

import json
import re
import shutil
import uuid
from pathlib import Path
from typing import Any

from visorag.config import SUPPORTED_EXTENSIONS, VALID_DOC_TYPES, VALID_QUERY_TYPES, get_config
from visorag.features import answer_generation, document_ingestion, visual_retrieval
from visorag.logging import log


def _err(request_id: str, status: int, code: str, detail: str) -> dict:
    """Structured error response. ``__status__`` is consumed by the API layer."""

    return {"request_id": request_id, "__status__": status, "error": code, "detail": detail}


def _coerce_value(value_str: str) -> Any:
    value = value_str.strip().strip("\"' ")
    if value.lower() in ("null", "none", "n/a", "na", "not found", "-", ""):
        return None
    cleaned = re.sub(r"[$]", "", value).strip()
    cleaned = re.sub(r",", "", cleaned)
    try:
        if "." in cleaned:
            return float(cleaned)
        return int(cleaned)
    except (TypeError, ValueError):
        return value


def _parse_extraction_json(text: str, query: str) -> dict:
    """Parse LLM output into the notebook's flat extraction JSON contract."""

    del query
    text = text.strip()
    if not text:
        return {"extracted_text": None}

    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            wrapper_keys = {"answer", "result", "data", "response", "output", "extraction"}
            if len(parsed) == 1:
                only_key = list(parsed.keys())[0]
                inner = parsed[only_key]
                if only_key.lower() in wrapper_keys and isinstance(inner, dict):
                    return inner
            return parsed
    except (json.JSONDecodeError, ValueError):
        pass

    fenced = re.search(r"```(?:json)?\s*([\s\S]+?)\s*```", text)
    if fenced:
        try:
            parsed = json.loads(fenced.group(1).strip())
            if isinstance(parsed, dict):
                return parsed
        except (json.JSONDecodeError, ValueError):
            pass

    for pattern in (r"\{[\s\S]*?\}", r"\{[\s\S]+\}"):
        json_block = re.search(pattern, text)
        if json_block:
            try:
                parsed = json.loads(json_block.group(0))
                if isinstance(parsed, dict):
                    return parsed
            except (json.JSONDecodeError, ValueError):
                pass

    result = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("//"):
            continue
        match = re.match(r"^([a-zA-Z][a-zA-Z0-9_ \-]{0,40}?)\s*:\s*(.+)$", line)
        if match:
            key = match.group(1).strip().lower().replace(" ", "_").replace("-", "_")
            result[key] = _coerce_value(match.group(2))
    return result or {"extracted_text": text}


def process_request(
    file_bytes: bytes,
    filename: str,
    query: str,
    document_type: str,
    query_type: str,
    top_k: int = 5,
) -> dict:
    """Run the stateless 8-stage VisoRAG pipeline.

    This preserves the notebook signature and response contract:
    extraction mode returns flat JSON, factual/summary returns ``{"answer": str}``,
    and errors include ``request_id``, ``error``, ``detail``, and internal
    ``__status__`` for the API wrapper.
    """

    settings = get_config()
    request_id = str(uuid.uuid4())
    tmp_dir = Path(settings.requests_dir) / request_id
    tmp_dir.mkdir(parents=True, exist_ok=True)
    qdrant = None

    try:
        if not file_bytes:
            return _err(request_id, 400, "missing_file", "No file bytes received.")

        if len(file_bytes) > settings.max_upload_bytes:
            return _err(
                request_id,
                413,
                "file_too_large",
                f"File exceeds {settings.max_upload_bytes // (1024 * 1024)}MB limit.",
            )

        if not query or not query.strip():
            return _err(request_id, 400, "missing_query", "Query string is required.")

        safe_filename = document_ingestion.sanitize_filename(filename)
        ext = Path(safe_filename).suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS:
            return _err(
                request_id,
                400,
                "unsupported_file_type",
                f"Extension '{ext}' not supported. Use: pdf, docx, png, jpg, jpeg",
            )

        doc_type = (document_type or "").lower().strip()
        if doc_type not in VALID_DOC_TYPES:
            return _err(
                request_id,
                400,
                "invalid_document_type",
                f"document_type must be one of: {sorted(VALID_DOC_TYPES)}",
            )

        if doc_type != ext.lstrip("."):
            return _err(
                request_id,
                400,
                "header_mismatch",
                f"document_type '{doc_type}' does not match file extension '{ext}'.",
            )

        q_type = (query_type or "factual").lower().strip()
        if q_type not in VALID_QUERY_TYPES:
            return _err(
                request_id,
                400,
                "invalid_query_type",
                f"query_type must be one of: {sorted(VALID_QUERY_TYPES)}",
            )

        try:
            top_k = int(top_k)
        except Exception:
            return _err(request_id, 400, "invalid_top_k", "top_k must be an integer.")
        if not (1 <= top_k <= 20):
            return _err(request_id, 400, "invalid_top_k", "top_k must be between 1 and 20.")

        file_path = tmp_dir / safe_filename
        file_path.write_bytes(file_bytes)
        pages_dir = tmp_dir / "pages"
        pages_dir.mkdir(exist_ok=True)
        log(f"[{request_id[:8]}] '{safe_filename}' - '{query[:60]}'", "info")

        try:
            page_images = document_ingestion.ingest_file_to_images(
                str(file_path), str(pages_dir), settings
            )
        except Exception as exc:
            return _err(request_id, 422, "rendering_failed", str(exc))

        if not page_images:
            return _err(
                request_id,
                422,
                "empty_document",
                "Document rendered to 0 pages. Check file integrity.",
            )

        try:
            page_embeddings = visual_retrieval.embed_pages(page_images, settings)
        except Exception as exc:
            return _err(request_id, 500, "embedding_failed", f"Page embedding error: {exc}")

        try:
            qdrant = visual_retrieval.create_qdrant_client(settings)
            point_count = visual_retrieval.index_pages(
                qdrant, page_embeddings, pages_dir, file_path, ext, settings
            )
            log(f"Indexed {point_count} page point(s).", "success")
        except Exception as exc:
            return _err(request_id, 500, "qdrant_error", f"Qdrant indexing error: {exc}")

        try:
            query_vec = visual_retrieval.embed_query(query, settings)
        except Exception as exc:
            return _err(request_id, 500, "embedding_failed", f"Query embedding error: {exc}")

        try:
            retrieved = visual_retrieval.retrieve_top_pages(
                qdrant, query_vec, top_k, len(page_images), settings
            )
        except Exception as exc:
            return _err(request_id, 500, "qdrant_error", f"Retrieval error: {exc}")

        if not retrieved:
            return _err(request_id, 422, "empty_retrieval", "No document pages were retrieved.")

        try:
            answer_text = answer_generation.generate_answer(retrieved, query, q_type, settings)
        except RuntimeError as exc:
            if "all_llm_failed" in str(exc):
                return _err(
                    request_id, 503, "llm_unavailable", "Local Qwen2.5-VL inference failed."
                )
            return _err(request_id, 500, "pipeline_error", str(exc))
        except Exception as exc:
            return _err(request_id, 500, "pipeline_error", str(exc))

        if q_type == "extraction":
            return _parse_extraction_json(answer_text, query)
        return {"answer": answer_text}

    finally:
        shutil.rmtree(str(tmp_dir), ignore_errors=True)
        if qdrant is not None:
            del qdrant
        if settings.device == "cuda":
            try:
                import torch

                torch.cuda.empty_cache()
            except Exception:
                pass
        log(f"Cleanup request {request_id[:8]}", "success")
