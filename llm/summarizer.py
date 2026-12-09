"""Turn an extracted Document into detailed Korean notes with local Kanana.

The UI calls load_local_model once, then summarize_document for each request.
Use the installed model folder. Keep file parsing, network downloads and
widget updates outside this module. Return display-ready Korean text.
"""

from pathlib import Path
import os
from typing import Any

from extractors.readers import Document, TextBlock

from llm.prompts import SummaryStyle, build_messages
from preprocessing.chunking import chunk_blocks


def select_device(torch, preference=None):
    """Choose a visible GPU automatically or validate an explicit override."""
    value = (preference or os.environ.get("KANANA_DEVICE", "auto")).lower().strip()
    if value == "cpu":
        return "cpu"
    if value == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if value == "cuda" or (value.startswith("cuda:") and value[5:].isdigit()):
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA is unavailable. Check the driver and PyTorch build or set KANANA_DEVICE=cpu.")
        if ":" in value and int(value[5:]) >= torch.cuda.device_count():
            raise ValueError("Requested CUDA device is not visible.")
        return value
    raise ValueError("KANANA_DEVICE must be auto, cpu, cuda or cuda:N.")


def load_local_model(model_directory: Path) -> tuple[Any, Any]:
    """Return (tokenizer, model) loaded from the same installed directory.

    Use Transformers' AutoTokenizer and AutoModelForCausalLM with
    local_files_only=True. Select a supported device and dtype and use eval().
    Check: a missing folder produces an actionable error without a download.
    """
    if not model_directory.is_dir():
        raise FileNotFoundError(f"Model folder missing: {model_directory}. Set KANANA_MODEL_DIR.")
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    device = select_device(torch)
    dtype = torch.float16 if device.startswith("cuda") else torch.float32
    tokenizer = AutoTokenizer.from_pretrained(model_directory, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(model_directory, local_files_only=True, torch_dtype=dtype)
    return tokenizer, model.to(device).eval()


def generate_notes(messages: list[dict[str, str]], tokenizer: Any, model: Any,
                   output_budget: int) -> str:
    """Apply the chat template, run generate and decode only new token IDs.

    Use torch.inference_mode(), the model's device, max_new_tokens and
    do_sample=False. Check with a small test double that the decoded output
    excludes the original prompt. Record one separate real-model result.
    """
    import torch

    prompt = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                                           return_tensors="pt").to(model.device)
    with torch.inference_mode():
        result = model.generate(prompt, attention_mask=torch.ones_like(prompt),
                                max_new_tokens=output_budget, do_sample=False,
                                pad_token_id=tokenizer.eos_token_id)
    notes = tokenizer.decode(result[0][prompt.shape[1]:], skip_special_tokens=True).strip()
    if not notes:
        raise ValueError("The local model returned no notes.")
    return notes


def summarize_document(document: Document, style: SummaryStyle,
                       tokenizer: Any, model: Any, on_progress=None) -> str:
    """Coordinate prompt budgeting, generation and final assembly.

    Read the installed model's context limit. For short inputs generate once.
    For long inputs generate section notes, then combine them in bounded
    groups, preserving distinct findings and removing repetition. Leave the
    title and extraction warnings for the UI. Check that a final-section
    conclusion survives and the result contains only source-supported facts.
    """
    limit = int(model.config.max_position_embeddings)
    # Limit attention memory on consumer GPUs while still covering every block.
    if getattr(getattr(model, "device", None), "type", None) == "cuda":
        limit = min(limit, 4096)
    budget = min(384, max(1, limit // 5))
    def generate(passage):
        return generate_notes(build_messages(passage, style), tokenizer, model, budget)

    chunks = chunk_blocks(document.blocks, tokenizer, style, limit, budget)
    notes = []
    for number, chunk in enumerate(chunks, 1):
        if on_progress:
            on_progress(f"Summarizing section {number} of {len(chunks)}...")
        notes.append(generate(chunk))
    while len(notes) > 1:
        blocks = [TextBlock(note, f"section {i}") for i, note in enumerate(notes, 1)]
        groups = chunk_blocks(blocks, tokenizer, style, limit, budget)
        if len(groups) >= len(notes):
            break  # Keep all section notes if another pass cannot reduce them.
        if on_progress:
            on_progress(f"Combining {len(notes)} section summaries...")
        notes = [generate(group) for group in groups]
    return "\n\n".join(notes)
