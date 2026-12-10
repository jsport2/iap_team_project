"""Turn an extracted Document into detailed Korean notes with local Kanana.

The UI calls load_local_model once, then summarize_document for each request.
Use the installed model folder. Keep file parsing, network downloads and
widget updates outside this module. Return display-ready Korean text.
"""

from pathlib import Path
from time import monotonic
from progress import emit
import os
from typing import Any

from extractors.readers import Document, TextBlock

from llm.prompts import SummaryStyle, build_messages
from preprocessing.chunking import chunk_blocks


def usable_gpu(torch, device):
    """Exercise FP16 compute as well as driver discovery."""
    try:
        x = torch.ones((2, 2), dtype=torch.float16, device=device)
        return (x @ x)[0, 0].item() == 2
    except (RuntimeError, NotImplementedError, AssertionError, OSError):
        return False


def device_label(torch, device):
    device = str(device)
    if device.startswith("cuda"):
        return "CUDA  /  " + torch.cuda.get_device_name(torch.device(device))
    if device.startswith("mps"):
        return "Metal  /  Apple GPU"
    return "CPU  /  Local inference"


def select_device(torch, preference=None):
    """Choose a visible GPU automatically or validate an explicit override."""
    value = (preference or os.environ.get("KANANA_DEVICE", "auto")).lower().strip()
    if value == "cpu":
        return "cpu"
    if value == "auto":
        if torch.cuda.is_available():
            for index in range(torch.cuda.device_count()):
                device = "cuda" if index == 0 else f"cuda:{index}"
                if usable_gpu(torch, device):
                    return device
        if torch.backends.mps.is_available() and usable_gpu(torch, "mps"):
            return "mps"
        return "cpu"
    if value == "mps":
        if not torch.backends.mps.is_available() or not usable_gpu(torch, "mps"):
            raise RuntimeError("Metal GPU acceleration is unavailable.")
        return value
    if value == "cuda" or (value.startswith("cuda:") and value[5:].isdigit()):
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA is unavailable. Check the driver and PyTorch build or set KANANA_DEVICE=cpu.")
        if ":" in value and int(value[5:]) >= torch.cuda.device_count():
            raise ValueError("Requested CUDA device is not visible.")
        return value
    raise ValueError("KANANA_DEVICE must be auto, cpu, mps, cuda or cuda:N.")


def load_local_model(model_directory: Path, preference=None) -> tuple[Any, Any]:
    """Return (tokenizer, model) loaded from the same installed directory.

    Use Transformers' AutoTokenizer and AutoModelForCausalLM with
    local_files_only=True. Select a supported device and dtype and use eval().
    Check: a missing folder produces an actionable error without a download.
    """
    if not model_directory.is_dir():
        raise FileNotFoundError(f"Model folder missing: {model_directory}. Set KANANA_MODEL_DIR.")
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    device = select_device(torch, preference)
    dtype = torch.float32 if device == "cpu" else torch.float16
    tokenizer = AutoTokenizer.from_pretrained(model_directory, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(model_directory, local_files_only=True, torch_dtype=dtype)
    return tokenizer, model.to(device).eval()


def generate_notes(messages: list[dict[str, str]], tokenizer: Any, model: Any,
                   output_budget: int, on_tokens=None) -> str:
    """Apply the chat template, run generate and decode only new token IDs.

    Use torch.inference_mode(), the model's device, max_new_tokens and
    do_sample=False. Check with a small test double that the decoded output
    excludes the original prompt. Record one separate real-model result.
    """
    import torch

    prompt = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                                           return_tensors="pt").to(model.device)
    options = {}
    if on_tokens:
        from transformers import StoppingCriteriaList
        prompt_length = prompt.shape[-1]
        last = -1.0
        def count_tokens(input_ids, scores, **kwargs):
            nonlocal last
            now = monotonic()
            if now - last >= 0.12:
                on_tokens(input_ids.shape[-1] - prompt_length)
                last = now
            return False
        options["stopping_criteria"] = StoppingCriteriaList([count_tokens])
    with torch.inference_mode():
        result = model.generate(prompt, attention_mask=torch.ones_like(prompt),
                                max_new_tokens=output_budget, do_sample=False,
                                pad_token_id=tokenizer.eos_token_id, **options)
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
    if getattr(getattr(model, "device", None), "type", None) in {"cuda", "mps"}:
        limit = min(limit, 4096)
    budget = min(2048 if style == "paper" else 1024, max(1, limit // 5))
    def generate_batch(passages, label):
        results = []
        total = len(passages)
        for number, passage in enumerate(passages, 1):
            title = f"{label} {number} / {total}"
            def tick(tokens):
                emit(on_progress, title, tokens, budget, f"{tokens} / {budget} max output tokens")
            params = {}
            if on_progress:
                tick(0)
                params["on_tokens"] = tick
            results.append(generate_notes(build_messages(passage, style), tokenizer, model, budget, **params))
            emit(on_progress, title, 1, 1, "Section complete")
        return results

    emit(on_progress, "Preparing document sections")
    chunks = chunk_blocks(document.blocks, tokenizer, style, limit, budget)
    notes = generate_batch(chunks, "Summarizing section")
    while len(notes) > 1:
        blocks = [TextBlock(note, f"section {i}") for i, note in enumerate(notes, 1)]
        groups = chunk_blocks(blocks, tokenizer, style, limit, budget)
        if len(groups) >= len(notes):
            break  # Keep all section notes if another pass cannot reduce them.
        notes = generate_batch(groups, "Combining group")
    return "\n\n".join(notes)
