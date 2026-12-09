"""Run an installed, windowed executable offline and validate its JSON report."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def make_fixture(folder):
    import torch
    from tokenizers import Tokenizer, models, pre_tokenizers
    from transformers import LlamaConfig, LlamaForCausalLM, PreTrainedTokenizerFast
    vocab = {"verified": 0, "[PAD]": 1, "[BOS]": 2, "[EOS]": 3, "[UNK]": 4}
    backend = Tokenizer(models.WordLevel(vocab, unk_token="[UNK]"))
    backend.pre_tokenizer = pre_tokenizers.Whitespace()
    tok = PreTrainedTokenizerFast(tokenizer_object=backend, pad_token="[PAD]", bos_token="[BOS]",
                                  eos_token="[EOS]", unk_token="[UNK]")
    tok.chat_template = "{% for m in messages %}{{ m.content }} {% endfor %}"
    tok.save_pretrained(folder)
    model = LlamaForCausalLM(LlamaConfig(vocab_size=len(vocab), hidden_size=16, intermediate_size=32,
        num_hidden_layers=1, num_attention_heads=2, num_key_value_heads=2, max_position_embeddings=512,
        bos_token_id=2, eos_token_id=3, pad_token_id=1))
    with torch.no_grad():
        for param in model.parameters():
            param.zero_()
    model.save_pretrained(folder)


def main():
    exe = Path(sys.argv[1]).resolve(strict=True)
    with TemporaryDirectory() as temporary:
        root = Path(temporary)
        model = root / "model"
        make_fixture(model)
        report = root / "install-report.json"
        env = {**os.environ, "KANANA_MODEL_DIR": str(model), "KANANA_DEVICE": "auto",
               "HF_HUB_OFFLINE": "1", "OMP_NUM_THREADS": "1"}
        for key in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV"):
            env.pop(key, None)
        proc = subprocess.run([str(exe), "--verify-install", str(report)], env=env, cwd=root, timeout=240)
        data = json.loads(report.read_text(encoding="utf-8")) if report.is_file() else {}
        if proc.returncode or not data.get("ok") or not data.get("frozen") or "verified" not in data.get("summary", ""):
            raise RuntimeError(f"Installed app failed: exit {proc.returncode}, report {data}")
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from llm.summarizer import select_device
        import torch
        device = select_device(torch, "auto").split(":")[0]
        if data["device"] != device or (sys.platform == "win32" and data["cuda_build"] != "12.4"):
            raise RuntimeError(f"Unexpected installed runtime: {data}")
        print("Verified device:", device, "CUDA build:", data["cuda_build"])
        print("Installed Tk window, reader, tokenizer and PyTorch/Llama generation passed:", data["title"])


if __name__ == "__main__":
    main()
