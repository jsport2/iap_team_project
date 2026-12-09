import unittest
from unittest.mock import Mock

from llm.summarizer import select_device


class DeviceTests(unittest.TestCase):
    def test_auto_and_explicit_cpu(self):
        runtime = Mock()
        runtime.cuda.is_available.return_value = True
        self.assertEqual(select_device(runtime, "auto"), "cuda")
        self.assertEqual(select_device(runtime, "cpu"), "cpu")
        runtime.cuda.is_available.return_value = False
        self.assertEqual(select_device(runtime, "auto"), "cpu")
        with self.assertRaisesRegex(RuntimeError, "unavailable"):
            select_device(runtime, "cuda")

    def test_visible_index_and_invalid_device(self):
        runtime = Mock()
        runtime.cuda.is_available.return_value = True
        runtime.cuda.device_count.return_value = 2
        self.assertEqual(select_device(runtime, "cuda:1"), "cuda:1")
        for invalid in ("cuda:2", "cuda:-1", "4070"):
            with self.assertRaises(ValueError):
                select_device(runtime, invalid)
