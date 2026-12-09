import os
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from llm.summarizer import select_device


class DeviceTests(unittest.TestCase):
    def test_auto_and_explicit_cpu(self):
        runtime = Mock()
        runtime.cuda.is_available.return_value = True
        runtime.cuda.device_count.return_value = 1
        runtime.backends.mps.is_available.return_value = False
        with patch("llm.summarizer.usable_gpu", return_value=True):
            self.assertEqual(select_device(runtime, "auto"), "cuda")
        self.assertEqual(select_device(runtime, "cpu"), "cpu")
        runtime.cuda.is_available.return_value = False
        self.assertEqual(select_device(runtime, "auto"), "cpu")
        with self.assertRaisesRegex(RuntimeError, "unavailable"):
            select_device(runtime, "cuda")

    def test_metal_and_unusable_accelerator(self):
        runtime = Mock()
        runtime.cuda.is_available.return_value = False
        runtime.backends.mps.is_available.return_value = True
        with patch("llm.summarizer.usable_gpu", return_value=True):
            self.assertEqual(select_device(runtime, "auto"), "mps")
        with patch("llm.summarizer.usable_gpu", return_value=False):
            self.assertEqual(select_device(runtime, "auto"), "cpu")

    def test_auto_retries_accelerator_failure_on_cpu_and_caches_it(self):
        from desktop import window
        directory = Path("model")
        gpu, cpu = (Mock(), Mock()), (Mock(), Mock())
        cache = {}
        with patch.dict(os.environ, KANANA_DEVICE="auto"), patch.object(window, "extract_document"), \
                patch.object(window, "load_local_model", side_effect=[gpu, cpu]) as load, \
                patch.object(window, "summarize_document", side_effect=[RuntimeError("CUDA out of memory"), "ok", "again"]):
            self.assertEqual(window.process_request("notice", "news", directory, cache)[1], "ok")
            self.assertEqual(window.process_request("notice", "news", directory, cache)[1], "again")
            self.assertIs(cache[directory], cpu)
            load.assert_called_with(directory, preference="cpu")
            self.assertEqual(load.call_count, 2)

    def test_visible_index_and_invalid_device(self):
        runtime = Mock()
        runtime.cuda.is_available.return_value = True
        runtime.cuda.device_count.return_value = 2
        self.assertEqual(select_device(runtime, "cuda:1"), "cuda:1")
        for invalid in ("cuda:2", "cuda:-1", "4070"):
            with self.assertRaises(ValueError):
                select_device(runtime, invalid)
