"""Local Qwen2.5-VL answer generation."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from PIL import Image

from visorag.config import QWEN_EOS_TOKEN_IDS, Config, get_config
from visorag.logging import log

_EXTRACTION_SYSTEM = (
    "You are a precise document field extraction assistant.\n\n"
    "PRIMARY RULES:\n"
    "1. Extract ONLY the requested fields from the document images.\n"
    "2. Return a valid JSON object with ONLY the requested field names as keys.\n"
    "3. Use exact field names from the query - lowercase, underscores for spaces.\n"
    "4. Numbers must be numeric JSON values. Strip currency symbols. No commas.\n"
    "5. Dates must be strings in the exact format visible in the document.\n"
    "6. If a field is missing or unreadable, set its value to null.\n"
    "7. Do NOT add explanations, page numbers, or commentary.\n"
    '8. Do NOT wrap the result in {"answer": {...}} or any other container.\n'
    "9. Return ONLY the JSON object - no markdown code fences, no preamble."
)

_GENERAL_SYSTEM = (
    "You are a precise document question-answering assistant.\n\n"
    "PRIMARY RULES:\n"
    "1. Answer ONLY using information visible in the provided page images.\n"
    "2. Be specific - quote exact values, prices, names, and dates visible on the pages.\n"
    "3. Do NOT mention page numbers, retrieval scores, or internal system details.\n"
    "4. Scan all visible content, including tables, headers, footers, and margins.\n"
    "5. If the answer is genuinely absent, say so explicitly. Never fabricate."
)

vl_model: Any = None
vl_processor: Any = None


def is_vl_model_loaded() -> bool:
    return vl_model is not None and vl_processor is not None


def _load_api_key(secret_name: str) -> str:
    """Compatibility helper from the notebook; local Qwen inference does not require it."""

    try:
        from google.colab import userdata as colab_userdata

        value = colab_userdata.get(secret_name)
        if value:
            return value
    except Exception:
        pass
    return os.environ.get(secret_name, "")


def load_vl_model(config: Config | None = None) -> None:
    """Lazy-load local Qwen2.5-VL with the notebook's 4-bit NF4 settings."""

    global vl_model, vl_processor
    if vl_model is not None:
        return

    settings = config or get_config()
    try:
        import torch
        from transformers import (
            AutoProcessor,
            BitsAndBytesConfig,
            Qwen2_5_VLForConditionalGeneration,
        )
    except Exception as exc:  # pragma: no cover - runtime dependency path
        raise RuntimeError("Install VisoRAG with the [gpu] extra to load Qwen2.5-VL.") from exc

    if settings.device != "cuda":
        raise RuntimeError("Qwen2.5-VL runtime requires CUDA, matching the notebook runtime.")

    bnb_cfg = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float16,
        bnb_4bit_use_double_quant=True,
    )
    vl_processor = AutoProcessor.from_pretrained(
        settings.qwen_model_id,
        min_pixels=settings.qwen_min_pixels,
        max_pixels=settings.qwen_max_pixels,
    )
    vl_model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
        settings.qwen_model_id,
        quantization_config=bnb_cfg,
        device_map="cuda",
        torch_dtype=torch.float16,
    )
    vl_model.eval()
    log(f"Loaded {settings.qwen_model_id}.", "success")


def generate_answer(
    retrieved_pages: list[dict],
    query: str,
    query_type: str = "factual",
    config: Config | None = None,
) -> str:
    """Generate an answer from retrieved page images using local Qwen2.5-VL."""

    settings = config or get_config()
    load_vl_model(settings)

    try:
        import torch
        from qwen_vl_utils import process_vision_info
    except Exception as exc:  # pragma: no cover - runtime dependency path
        raise RuntimeError("all_llm_failed: Qwen runtime dependencies are missing.") from exc

    system_prompt = _EXTRACTION_SYSTEM if query_type == "extraction" else _GENERAL_SYSTEM
    user_content: list[dict] = []
    pages_loaded = 0

    for page in retrieved_pages:
        img_path = page["image_path"]
        if not Path(img_path).exists():
            continue
        try:
            img = Image.open(img_path).convert("RGB")
            user_content.append({"type": "image", "image": img})
            pages_loaded += 1
        except Exception:
            continue

    if pages_loaded == 0:
        raise RuntimeError("all_llm_failed: No page images could be loaded for this request.")

    user_content.append({"type": "text", "text": f"Query type: {query_type}\nQuery: {query}"})
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_content},
    ]

    try:
        text_prompt = vl_processor.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )
        image_inputs, video_inputs = process_vision_info(messages)
        inputs = vl_processor(
            text=[text_prompt],
            images=image_inputs,
            videos=video_inputs,
            padding=True,
            return_tensors="pt",
        ).to("cuda")
    except Exception as exc:
        raise RuntimeError(f"all_llm_failed: Tokenisation error - {exc}") from exc

    try:
        with torch.inference_mode():
            generated_ids = vl_model.generate(
                **inputs,
                max_new_tokens=2048,
                do_sample=False,
                eos_token_id=QWEN_EOS_TOKEN_IDS,
                repetition_penalty=1.05,
            )
    except torch.cuda.OutOfMemoryError as exc:
        torch.cuda.empty_cache()
        raise RuntimeError(
            "all_llm_failed: CUDA OOM on T4. Reduce VISORAG_QWEN_MAX_PIXELS and retry."
        ) from exc
    except Exception as exc:
        raise RuntimeError(f"all_llm_failed: Inference error - {exc}") from exc

    generated_ids_trimmed = [
        out_ids[len(in_ids) :]
        for in_ids, out_ids in zip(inputs.input_ids, generated_ids, strict=True)
    ]
    answer = vl_processor.batch_decode(
        generated_ids_trimmed,
        skip_special_tokens=True,
        clean_up_tokenization_spaces=False,
    )[0].strip()

    del inputs, generated_ids, generated_ids_trimmed
    if settings.device == "cuda":
        torch.cuda.empty_cache()
    return answer
