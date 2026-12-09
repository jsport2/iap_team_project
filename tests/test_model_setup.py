"""Offline tests for first-run model setup."""

from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType
from unittest.mock import patch
import sys
import unittest

from llm import model_setup


class ModelSetupTests(unittest.TestCase):
    def test_detects_complete_model(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("config.json", "tokenizer.json", "tokenizer_config.json", "model.safetensors"):
                (root / name).write_bytes(b"x")
            self.assertTrue(model_setup.is_model_installed(root))

    def test_downloads_pinned_model_when_missing(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            calls = []

            fake = ModuleType("huggingface_hub")

            def snapshot_download(**kwargs):
                calls.append(kwargs)
                for name in ("config.json", "tokenizer.json", "tokenizer_config.json", "model.safetensors"):
                    (root / name).write_bytes(b"x")

            fake.snapshot_download = snapshot_download
            messages = []
            with patch.dict(sys.modules, {"huggingface_hub": fake}):
                result = model_setup.ensure_model_installed(root, messages.append)

            self.assertEqual(result, root)
            self.assertTrue(model_setup.is_model_installed(root))
            self.assertEqual(calls[0]["repo_id"], model_setup.MODEL_REPO_ID)
            self.assertEqual(calls[0]["revision"], model_setup.MODEL_REVISION)
            self.assertIn("Downloading Kanana model", messages[0])
            self.assertIn("installation complete", messages[-1])


if __name__ == "__main__":
    unittest.main()
