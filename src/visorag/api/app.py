"""FastAPI app factory for VisoRAG."""

from __future__ import annotations

import json
import threading
from collections.abc import Callable
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from visorag.config import QWEN_MODEL_ID, SUPPORTED_EXTENSIONS, Config, get_config
from visorag.features import answer_generation, document_ingestion, visual_retrieval
from visorag.pipeline import process_request

QUERY_LOCK = threading.Lock()


async def _read_upload_limited(upload: UploadFile, max_bytes: int) -> bytes:
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await upload.read(1024 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise ValueError(f"File exceeds {max_bytes // (1024 * 1024)}MB limit.")
        chunks.append(chunk)
    return b"".join(chunks)


def create_app(
    config: Config | None = None,
    processor: Callable[[bytes, str, str, str, str, int], dict] = process_request,
) -> FastAPI:
    """Create the notebook-compatible local API."""

    settings = config or get_config()
    security = HTTPBearer(auto_error=False)

    app = FastAPI(
        title="VisoRAG v8 Local API",
        version="8.0",
        docs_url="/docs",
        redoc_url=None,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def verify_token(credentials: HTTPAuthorizationCredentials | None = Depends(security)) -> bool:
        if credentials is None or credentials.scheme.lower() != "bearer":
            raise HTTPException(
                status_code=401,
                detail={"error": "unauthorized", "detail": "Missing Bearer token."},
            )
        if credentials.credentials != settings.api_token:
            raise HTTPException(
                status_code=401,
                detail={"error": "unauthorized", "detail": "Invalid API token."},
            )
        return True

    @app.exception_handler(HTTPException)
    async def http_exc(_, exc: HTTPException):
        if isinstance(exc.detail, dict) and "error" in exc.detail:
            return JSONResponse(status_code=exc.status_code, content=exc.detail)
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": "http_error", "detail": str(exc.detail)},
        )

    @app.exception_handler(RequestValidationError)
    async def val_exc(_, exc: RequestValidationError):
        return JSONResponse(
            status_code=422,
            content={"error": "validation_error", "detail": str(exc)},
        )

    @app.get("/")
    def root() -> dict:
        return {
            "service": "VisoRAG v8 Local API",
            "version": "8.0",
            "status": "online",
            "docs": f"http://{settings.api_host}:{settings.api_port}/docs",
            "auth": "Bearer token required on POST /query",
        }

    @app.get("/health")
    def health() -> dict:
        return {
            "status": "ok",
            "retrieval_model_loaded": visual_retrieval.is_retrieval_model_loaded(),
            "vl_model_loaded": answer_generation.is_vl_model_loaded(),
            "device": settings.device,
            "vl_model": settings.qwen_model_id or QWEN_MODEL_ID,
        }

    @app.post("/query")
    async def query_endpoint(
        file: UploadFile = File(...),
        query: str = Form(...),
        query_type: str = Form("factual"),
        document_type: str | None = Form(None),
        top_k: str = Form("5"),
        _: bool = Depends(verify_token),
    ):
        if not query or not query.strip():
            return JSONResponse(
                status_code=400,
                content={"error": "missing_query", "detail": "query is required."},
            )

        if not file or not file.filename:
            return JSONResponse(
                status_code=400,
                content={"error": "missing_file", "detail": "file is required."},
            )

        safe_name = document_ingestion.sanitize_filename(file.filename)
        ext = Path(safe_name).suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS:
            return JSONResponse(
                status_code=400,
                content={
                    "error": "unsupported_file_type",
                    "detail": "Supported: pdf, docx, png, jpg, jpeg",
                },
            )

        doc_type = (document_type or ext.lstrip(".")).lower().strip()
        q_type = (query_type or "factual").lower().strip()

        try:
            top_k_int = int(top_k)
        except Exception:
            return JSONResponse(
                status_code=400,
                content={"error": "invalid_top_k", "detail": "top_k must be an integer."},
            )

        try:
            file_bytes = await _read_upload_limited(file, settings.max_upload_bytes)
        except ValueError as exc:
            return JSONResponse(
                status_code=413,
                content={"error": "file_too_large", "detail": str(exc)},
            )
        except Exception as exc:
            return JSONResponse(
                status_code=400,
                content={"error": "upload_read_failed", "detail": str(exc)},
            )
        finally:
            await file.close()

        if not file_bytes:
            return JSONResponse(
                status_code=400,
                content={"error": "missing_file", "detail": "Uploaded file is empty."},
            )

        with QUERY_LOCK:
            result = processor(file_bytes, safe_name, query, doc_type, q_type, top_k_int)

        if "error" in result:
            status = int(result.get("__status__", 500))
            return JSONResponse(
                status_code=status,
                content={
                    "request_id": result.get("request_id", "unknown"),
                    "error": result.get("error", "pipeline_error"),
                    "detail": result.get("detail", "Request failed."),
                },
            )

        try:
            clean_json_str = json.dumps(result, ensure_ascii=False)
            final_result = json.loads(clean_json_str)
        except (json.JSONDecodeError, TypeError):
            final_result = result

        return JSONResponse(content=final_result)

    return app
