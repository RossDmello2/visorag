"""Configuration for the VisoRAG runtime."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".png", ".jpg", ".jpeg"}
VALID_DOC_TYPES = {"pdf", "docx", "png", "jpg", "jpeg"}
VALID_QUERY_TYPES = {"factual", "summary", "extraction"}

QWEN_MODEL_ID = "Qwen/Qwen2.5-VL-3B-Instruct"
QWEN_MIN_PIXELS = 256 * 28 * 28
QWEN_MAX_PIXELS = 1280 * 28 * 28
QWEN_EOS_TOKEN_IDS = [151645, 151643]


def _default_device() -> str:
    explicit = os.environ.get("VISORAG_DEVICE")
    if explicit:
        return explicit
    try:
        import torch

        return "cuda" if torch.cuda.is_available() else "cpu"
    except Exception:
        return "cpu"


def _default_requests_dir() -> str:
    return os.environ.get("VISORAG_REQUESTS_DIR", str(Path("/tmp") / "VisoRAG" / "requests"))


@dataclass(frozen=True)
class Config:
    """Runtime settings derived from the notebook defaults and environment."""

    model_name: str = field(
        default_factory=lambda: os.environ.get("VISORAG_RETRIEVAL_MODEL", "vidore/colqwen2-v1.0")
    )
    device: str = field(default_factory=_default_device)
    requests_dir: str = field(default_factory=_default_requests_dir)
    collection_name: str = field(
        default_factory=lambda: os.environ.get("VISORAG_COLLECTION", "visorag_pages")
    )
    render_scale: float = field(
        default_factory=lambda: float(os.environ.get("VISORAG_RENDER_SCALE", "1.5"))
    )
    embed_batch: int = field(
        default_factory=lambda: int(os.environ.get("VISORAG_EMBED_BATCH", "1"))
    )
    top_k_default: int = field(
        default_factory=lambda: int(os.environ.get("VISORAG_TOP_K_DEFAULT", "5"))
    )
    max_pages: int = field(default_factory=lambda: int(os.environ.get("VISORAG_MAX_PAGES", "200")))
    score_warn_threshold: float = field(
        default_factory=lambda: float(os.environ.get("VISORAG_SCORE_WARN_THRESHOLD", "13.0"))
    )
    max_upload_bytes: int = field(
        default_factory=lambda: int(
            os.environ.get("VISORAG_MAX_UPLOAD_BYTES", str(25 * 1024 * 1024))
        )
    )
    api_host: str = field(default_factory=lambda: os.environ.get("VISORAG_API_HOST", "127.0.0.1"))
    api_port: int = field(default_factory=lambda: int(os.environ.get("VISORAG_API_PORT", "8000")))
    api_token: str = field(
        default_factory=lambda: os.environ.get("VISORAG_API_TOKEN", "test_bearer_123")
    )
    qwen_model_id: str = field(
        default_factory=lambda: os.environ.get("VISORAG_QWEN_MODEL", QWEN_MODEL_ID)
    )
    qwen_min_pixels: int = field(
        default_factory=lambda: int(os.environ.get("VISORAG_QWEN_MIN_PIXELS", str(QWEN_MIN_PIXELS)))
    )
    qwen_max_pixels: int = field(
        default_factory=lambda: int(os.environ.get("VISORAG_QWEN_MAX_PIXELS", str(QWEN_MAX_PIXELS)))
    )


def get_config() -> Config:
    """Return a fresh config so tests and CLI calls can change env vars safely."""

    return Config()
