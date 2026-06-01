"""FastAPI integration for VisoRAG."""

from .app import QUERY_LOCK, create_app

__all__ = ["QUERY_LOCK", "create_app"]
