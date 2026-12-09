"""Time first and repeated summaries of one UTF-8 notice with the real model."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from statistics import median
from time import perf_counter

from extractors.readers import extract_document
from llm.model_setup import default_model_directory
from llm.summarizer import load_local_model, summarize_document


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", required=True, choices=["cpu", "cuda"])
    parser.add_argument("--file", type=Path, default=Path("examples/library-notice.txt"))
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    os.environ["KANANA_DEVICE"] = args.device
    import torch

    start = perf_counter()
    document = extract_document(str(args.file))
    tokenizer, model = load_local_model(default_model_directory())
    def sync():
        if model.device.type == "cuda":
            torch.cuda.synchronize(model.device)
    sync()
    loaded = perf_counter() - start
    times, summaries = [], []
    for _ in range(4):
        begin = perf_counter()
        notes = summarize_document(document, "news", tokenizer, model)
        sync()
        times.append(round(perf_counter() - begin, 3))
        summaries.append(notes)
    result = dict(input_sha256=hashlib.sha256(args.file.read_bytes()).hexdigest(),
                  style="news", torch=torch.__version__, device=str(model.device), dtype=str(model.dtype),
                  load_seconds=round(loaded, 3), first_request_seconds=round(loaded + times[0], 3),
                  warm_seconds=times[1:], warm_median_seconds=median(times[1:]),
                  stable_output=len(set(summaries)) == 1, summary=summaries[0])
    if model.device.type == "cuda":
        result.update(gpu=torch.cuda.get_device_name(model.device),
                      peak_allocated_mib=round(torch.cuda.max_memory_allocated()/2**20))
    data = json.dumps(result, ensure_ascii=False, indent=2)
    print(data, flush=True)
    if args.report:
        args.report.write_text(data + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
