"""ColQwen2 embeddings and per-request Qdrant retrieval."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from visorag.config import Config, get_config
from visorag.logging import log

_model: Any = None
_processor: Any = None


def is_retrieval_model_loaded() -> bool:
    return _model is not None and _processor is not None


def _torch_dtype(device: str) -> object:
    import torch

    return torch.float16 if device == "cuda" else torch.float32


def load_model(config: Config | None = None) -> None:
    """Lazy-load ColQwen2 retrieval model and processor."""

    global _model, _processor
    if _model is not None:
        return

    settings = config or get_config()
    try:
        from colpali_engine.models import ColQwen2, ColQwen2Processor
    except Exception as exc:  # pragma: no cover - runtime dependency path
        raise RuntimeError("Install VisoRAG with the [gpu] extra to load ColQwen2.") from exc

    log(f"Loading {settings.model_name} on {settings.device}.", "info")
    _processor = ColQwen2Processor.from_pretrained(settings.model_name)
    _model = ColQwen2.from_pretrained(
        settings.model_name,
        torch_dtype=_torch_dtype(settings.device),
        device_map={"": settings.device},
        attn_implementation="eager",
    )
    _model.eval()


def create_qdrant_client(config: Config | None = None) -> object:
    """Create the notebook-equivalent in-memory Qdrant collection."""

    settings = config or get_config()
    try:
        from qdrant_client import QdrantClient
        from qdrant_client.models import (
            BinaryQuantization,
            BinaryQuantizationConfig,
            Distance,
            MultiVectorComparator,
            MultiVectorConfig,
            VectorParams,
        )
    except Exception as exc:  # pragma: no cover - runtime dependency path
        raise RuntimeError("qdrant-client is required for visual retrieval.") from exc

    client = QdrantClient(":memory:")
    client.create_collection(
        collection_name=settings.collection_name,
        vectors_config=VectorParams(
            size=128,
            distance=Distance.COSINE,
            multivector_config=MultiVectorConfig(comparator=MultiVectorComparator.MAX_SIM),
        ),
        quantization_config=BinaryQuantization(binary=BinaryQuantizationConfig(always_ram=True)),
        on_disk_payload=False,
    )
    return client


def warmup_qdrant(client: object, points_count: int = 1, config: Config | None = None) -> None:
    if points_count == 0:
        return
    settings = config or get_config()
    try:
        client.query_points(
            collection_name=settings.collection_name,
            query=[[0.0] * 128],
            limit=1,
            with_payload=False,
        )
    except Exception:
        pass


def embed_pages(images: list[object], config: Config | None = None) -> list[object]:
    """Embed page images with ColQwen2 and return numpy arrays."""

    settings = config or get_config()
    load_model(settings)
    import torch

    all_embeddings = []
    for idx in range(0, len(images), settings.embed_batch):
        batch = images[idx : idx + settings.embed_batch]
        batch_input = _processor.process_images(batch)
        batch_input = {key: value.to(settings.device) for key, value in batch_input.items()}
        with torch.inference_mode():
            embs = _model(**batch_input)
        for row_idx in range(embs.shape[0]):
            all_embeddings.append(embs[row_idx].detach().float().cpu().numpy())
    return all_embeddings


def embed_query(query: str, config: Config | None = None) -> object:
    """Embed a query with ColQwen2 and return a numpy array."""

    settings = config or get_config()
    load_model(settings)
    import torch

    batch_input = _processor.process_queries([query])
    batch_input = {key: value.to(settings.device) for key, value in batch_input.items()}
    with torch.inference_mode():
        embs = _model(**batch_input)
    return embs[0].detach().float().cpu().numpy()


def _count_text_blocks(file_path: Path, ext: str, page_index: int) -> int:
    if ext not in {".pdf", ".docx"}:
        return 0
    try:
        import fitz

        doc = fitz.open(str(file_path))
        try:
            if page_index < len(doc):
                return len(doc[page_index].get_text("blocks"))
        finally:
            doc.close()
    except Exception:
        return 0
    return 0


def index_pages(
    client: object,
    page_embeddings: list[object],
    pages_dir: Path,
    file_path: Path,
    ext: str,
    config: Config | None = None,
) -> int:
    """Index page embeddings in Qdrant with notebook-compatible payloads."""

    settings = config or get_config()
    try:
        from qdrant_client.models import PointStruct
    except Exception as exc:  # pragma: no cover - runtime dependency path
        raise RuntimeError("qdrant-client is required for page indexing.") from exc

    points = []
    for idx, emb in enumerate(page_embeddings):
        image_path = str(pages_dir / f"page_{idx + 1}.jpg")
        points.append(
            PointStruct(
                id=str(uuid.uuid4()),
                vector=emb.tolist(),
                payload={
                    "page_num": idx + 1,
                    "image_path": image_path,
                    "text_blocks": _count_text_blocks(file_path, ext, idx),
                },
            )
        )
    client.upsert(collection_name=settings.collection_name, points=points)
    warmup_qdrant(client, len(points), settings)
    return len(points)


def retrieve_top_pages(
    client: object,
    query_vec: object,
    top_k: int,
    page_count: int,
    config: Config | None = None,
) -> list[dict]:
    """Retrieve top pages using MaxSim and return notebook-compatible dicts."""

    settings = config or get_config()
    try:
        from qdrant_client.models import QuantizationSearchParams, SearchParams
    except Exception as exc:  # pragma: no cover - runtime dependency path
        raise RuntimeError("qdrant-client is required for page retrieval.") from exc

    effective_top_k = min(top_k, page_count)
    results = client.query_points(
        collection_name=settings.collection_name,
        query=query_vec.tolist(),
        limit=effective_top_k * 3,
        with_payload=True,
        search_params=SearchParams(quantization=QuantizationSearchParams(rescore=True)),
    )
    sorted_results = sorted(results.points, key=lambda item: item.score, reverse=True)[
        :effective_top_k
    ]
    return [
        {
            "page_num": item.payload["page_num"],
            "score": round(item.score, 4),
            "image_path": item.payload["image_path"],
            "text_blocks": item.payload.get("text_blocks", 0),
        }
        for item in sorted_results
    ]
