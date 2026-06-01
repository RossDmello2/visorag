"""Document rendering and upload-file handling."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from visorag.config import Config, get_config


def sanitize_filename(filename: str) -> str:
    """Sanitize filename to safe characters only."""

    base = Path(filename or "upload").name
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", base).strip("._")
    return safe or "upload"


def render_pdf_to_images(
    pdf_path: str, scale: float | None = None, max_pages: int | None = None
) -> list[object]:
    """Render PDF pages to PIL RGB images."""

    try:
        import fitz
        from PIL import Image
    except Exception as exc:  # pragma: no cover - exercised only in GPU/runtime installs
        raise RuntimeError("PyMuPDF and Pillow are required for PDF rendering.") from exc

    settings = get_config()
    render_scale = settings.render_scale if scale is None else scale
    page_limit = settings.max_pages if max_pages is None else max_pages

    images: list[Image.Image] = []
    doc = fitz.open(pdf_path)
    try:
        mat = fitz.Matrix(render_scale, render_scale)
        for idx in range(min(len(doc), page_limit)):
            pix = doc[idx].get_pixmap(matrix=mat, colorspace=fitz.csRGB, alpha=False)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            images.append(img)
    finally:
        doc.close()
    return images


def save_page_jpeg(img: object, pages_dir: str, page_idx: int) -> str:
    """Save a PIL image as a stable page JPEG and return its path."""

    out_dir = Path(pages_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"page_{page_idx + 1}.jpg"
    img.save(out_path, format="JPEG", quality=92, subsampling=0, optimize=False)
    return str(out_path)


def _convert_docx_to_pdf(file_path: str, out_dir: str) -> str:
    """Convert DOCX to PDF through LibreOffice in headless mode."""

    libreoffice = shutil.which("libreoffice") or shutil.which("soffice")
    if libreoffice is None:
        raise RuntimeError("DOCX support requires LibreOffice or soffice on PATH.")

    result = subprocess.run(
        [
            libreoffice,
            "--headless",
            "--convert-to",
            "pdf",
            "--outdir",
            out_dir,
            file_path,
        ],
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "no converter output").strip()
        raise RuntimeError(f"DOCX conversion failed: {detail[-500:]}")

    pdf_path = Path(out_dir) / f"{Path(file_path).stem}.pdf"
    if not pdf_path.exists():
        raise RuntimeError("DOCX conversion did not produce a PDF.")
    return str(pdf_path)


def ingest_file_to_images(
    file_path: str,
    pages_dir: str,
    config: Config | None = None,
) -> list[object]:
    """Convert .pdf, .docx, .png, .jpg, or .jpeg into page images and JPEG files."""

    try:
        from PIL import Image
    except Exception as exc:  # pragma: no cover - exercised only in runtime installs
        raise RuntimeError("Pillow is required for image ingestion.") from exc

    settings = config or get_config()
    ext = Path(file_path).suffix.lower()

    if ext == ".pdf":
        images = render_pdf_to_images(file_path, settings.render_scale, settings.max_pages)
        for idx, image in enumerate(images):
            save_page_jpeg(image, pages_dir, idx)
        return images

    if ext == ".docx":
        with tempfile.TemporaryDirectory() as tmp:
            pdf_path = _convert_docx_to_pdf(file_path, tmp)
            images = render_pdf_to_images(pdf_path, settings.render_scale, settings.max_pages)
            for idx, image in enumerate(images):
                save_page_jpeg(image, pages_dir, idx)
            return images

    if ext in {".png", ".jpg", ".jpeg"}:
        img = Image.open(file_path).convert("RGB")
        save_page_jpeg(img, pages_dir, 0)
        return [img]

    raise RuntimeError("Unsupported file type. Use pdf, docx, png, jpg, or jpeg.")
