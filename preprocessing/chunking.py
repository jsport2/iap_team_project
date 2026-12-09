"""Group paragraphs within the formatted input budget."""
from itertools import accumulate
from typing import Any
from extractors.readers import TextBlock
from llm.prompts import SummaryStyle, build_messages


def chunk_blocks(blocks: list[TextBlock], tokenizer: Any, style: SummaryStyle,
                 context_limit: int, output_budget: int) -> list[str]:
    """Group ordered blocks into passages that fit the formatted chat prompt.

    Count tokens after apply_chat_template, reserving output_budget tokens.
    Keep whole blocks when possible and split a single oversized block by
    tokens. Check: a distinctive fact in the final block reaches a passage,
    and every formatted input plus its output budget fits context_limit.
    """
    def fits(text):
        prompt = tokenizer.apply_chat_template(build_messages(text, style), tokenize=True,
                                               add_generation_prompt=True)
        return len(prompt) + output_budget <= context_limit

    if output_budget <= 0 or not fits(""):
        raise ValueError("Model context is too small for the prompt and output budget.")
    # Probe groups of 1, 2, 4, ... paragraphs instead of re-tokenizing every
    # growing prefix. Only accept a group after checking its formatted prompt.
    texts = [b.text.strip() for b in blocks if b.text.strip()]
    # Bound temporary strings and tokenizer inputs for a single enormous page.
    # This is a sizing heuristic; the formatted token check still decides fit.
    char_cap = context_limit * 8
    offsets = [0, *accumulate(len(text) + 2 for text in texts)]
    chunks = []
    i = 0
    while i < len(texts):
        remaining = len(texts) - i
        best, probe = 0, 1
        def group(count):
            return "\n\n".join(texts[i:i + count])
        def fits_group(count):
            return offsets[i + count] - offsets[i] - 2 <= char_cap and fits(group(count))
        while fits_group(probe):
            best = probe
            if best == remaining:
                break
            probe = min(2 * probe, remaining)
        low, high = best + 1, probe - 1
        while low <= high:
            mid = (low + high) // 2
            if fits_group(mid):
                best, low = mid, mid + 1
            else:
                high = mid - 1
        if best:
            chunks.append(group(best))
            i += best
            continue
        # One block exceeds the context. Preserve Unicode and the final suffix.
        text = texts[i]
        start = 0
        while start < len(text):
            end = start
            low, high = start + 1, min(len(text), start + char_cap)
            while low <= high:
                mid = (low + high) // 2
                if fits(text[start:mid]):
                    end, low = mid, mid + 1
                else:
                    high = mid - 1
            if end == start:
                raise ValueError("A source character cannot fit in the model context.")
            chunks.append(text[start:end])
            start = end
        i += 1
    return chunks
