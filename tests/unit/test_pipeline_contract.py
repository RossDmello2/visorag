from __future__ import annotations

from pathlib import Path

import pytest

from visorag import pipeline
from visorag.features.document_ingestion import sanitize_filename


class FakeVector:
    shape = (1, 128)

    def tolist(self) -> list[list[float]]:
        return [[0.0] * 128]


def test_sanitize_filename_keeps_safe_basename() -> None:
    assert sanitize_filename("../invoice 01.pdf") == "invoice_01.pdf"
    assert sanitize_filename("...") == "upload"


def test_parse_extraction_unwraps_answer_object() -> None:
    parsed = pipeline._parse_extraction_json('{"answer": {"total_due": 6610.95}}', "total due")
    assert parsed == {"total_due": 6610.95}


def test_parse_extraction_line_fallback_coerces_values() -> None:
    parsed = pipeline._parse_extraction_json(
        "total due: $6,610.95\ninvoice number: BPXIN-00550", ""
    )
    assert parsed == {"total_due": 6610.95, "invoice_number": "BPXIN-00550"}


@pytest.mark.parametrize(
    ("kwargs", "code"),
    [
        (
            {"file_bytes": b"", "filename": "a.pdf", "query": "x", "document_type": "pdf"},
            "missing_file",
        ),
        (
            {"file_bytes": b"x", "filename": "a.exe", "query": "x", "document_type": "exe"},
            "unsupported_file_type",
        ),
        (
            {"file_bytes": b"x", "filename": "a.pdf", "query": "", "document_type": "pdf"},
            "missing_query",
        ),
        (
            {"file_bytes": b"x", "filename": "a.pdf", "query": "x", "document_type": "png"},
            "header_mismatch",
        ),
    ],
)
def test_process_request_validation_errors(
    monkeypatch, tmp_path: Path, kwargs: dict, code: str
) -> None:
    monkeypatch.setenv("VISORAG_REQUESTS_DIR", str(tmp_path))
    result = pipeline.process_request(query_type="factual", top_k=5, **kwargs)
    assert result["error"] == code
    assert "request_id" in result
    assert "__status__" in result


def test_process_request_rejects_top_k_out_of_range(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("VISORAG_REQUESTS_DIR", str(tmp_path))
    result = pipeline.process_request(b"x", "a.pdf", "x", "pdf", "factual", 21)
    assert result["error"] == "invalid_top_k"
    assert result["__status__"] == 400


def test_process_request_success_extraction_uses_flat_json(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("VISORAG_REQUESTS_DIR", str(tmp_path))
    _patch_runtime(monkeypatch)
    monkeypatch.setattr(
        pipeline.answer_generation,
        "generate_answer",
        lambda retrieved, query, query_type, config=None: '{"total_due": 6610.95}',
    )

    result = pipeline.process_request(
        b"pdf", "invoice.pdf", "Extract total due", "pdf", "extraction", 5
    )

    assert result == {"total_due": 6610.95}


def test_process_request_success_factual_wraps_answer(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("VISORAG_REQUESTS_DIR", str(tmp_path))
    _patch_runtime(monkeypatch)
    monkeypatch.setattr(
        pipeline.answer_generation,
        "generate_answer",
        lambda retrieved, query, query_type, config=None: "The total is 6610.95.",
    )

    result = pipeline.process_request(
        b"pdf", "invoice.pdf", "What is the total?", "pdf", "factual", 5
    )

    assert result == {"answer": "The total is 6610.95."}


def test_all_llm_failed_prefix_maps_to_503(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("VISORAG_REQUESTS_DIR", str(tmp_path))
    _patch_runtime(monkeypatch)

    def fail(*args, **kwargs):
        raise RuntimeError("all_llm_failed: no page images")

    monkeypatch.setattr(pipeline.answer_generation, "generate_answer", fail)

    result = pipeline.process_request(
        b"pdf", "invoice.pdf", "What is the total?", "pdf", "factual", 5
    )

    assert result["error"] == "llm_unavailable"
    assert result["__status__"] == 503


def _patch_runtime(monkeypatch) -> None:
    monkeypatch.setattr(
        pipeline.document_ingestion,
        "ingest_file_to_images",
        lambda file_path, pages_dir, config=None: [object()],
    )
    monkeypatch.setattr(
        pipeline.visual_retrieval,
        "embed_pages",
        lambda images, config=None: [FakeVector()],
    )
    monkeypatch.setattr(
        pipeline.visual_retrieval,
        "create_qdrant_client",
        lambda config=None: object(),
    )
    monkeypatch.setattr(
        pipeline.visual_retrieval,
        "index_pages",
        lambda client, page_embeddings, pages_dir, file_path, ext, config=None: 1,
    )
    monkeypatch.setattr(
        pipeline.visual_retrieval,
        "embed_query",
        lambda query, config=None: FakeVector(),
    )
    monkeypatch.setattr(
        pipeline.visual_retrieval,
        "retrieve_top_pages",
        lambda client, query_vec, top_k, page_count, config=None: [
            {"page_num": 1, "score": 1.0, "image_path": "page_1.jpg", "text_blocks": 0}
        ],
    )
