"""Download the team's pinned Kanana weights for local inference.

Install the downloader with: python -m pip install huggingface_hub
Run with: python scripts/download_kanana.py
Pass the printed directory to Transformers' from_pretrained() method.
"""

from huggingface_hub import snapshot_download


if __name__ == "__main__":
    # Pin both weights and tokenizer so every teammate loads the same model.
    model_directory = snapshot_download(
        repo_id="kakaocorp/kanana-1.5-2.1b-instruct-2505",
        revision="7df4bc35ccd610e451809d7106e1c3cf82bfd44c",
        allow_patterns=["*.safetensors", "*.json", "*.model", "*.txt", "*.jinja", "LICENSE*", "README.md"],
    )
    print(model_directory)
