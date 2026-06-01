"""Small extension contracts for feature modules."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class RetrievedPage:
    page_num: int
    score: float
    image_path: str
    text_blocks: int = 0


class DocumentIngestor(Protocol):
    def __call__(self, file_path: str, pages_dir: str) -> list[object]:
        """Render an uploaded document into page images."""


class VisualRetriever(Protocol):
    def __call__(self, images: list[object], query: str, top_k: int) -> list[RetrievedPage]:
        """Index page images and retrieve the most relevant pages."""


class AnswerGenerator(Protocol):
    def __call__(self, retrieved_pages: list[dict], query: str, query_type: str = "factual") -> str:
        """Generate an answer from retrieved page image paths."""


class RuntimePath(Protocol):
    def __fspath__(self) -> str:
        """Allow pathlib-compatible runtime paths."""


PathLike = str | Path | RuntimePath
