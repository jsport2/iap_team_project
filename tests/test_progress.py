from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from extractors.readers import extract_web, measured
from llm.download_progress import downloaded_bytes, observe_download
from progress import Progress


class ProgressTests(unittest.TestCase):
    def test_percent_and_unknown_total(self):
        self.assertEqual(Progress("a", 1, 3).percent, 33)
        self.assertIsNone(Progress("a").percent)
        self.assertEqual(Progress("a", 8, 5).percent, 100)

    def test_resumed_and_renamed_download(self):
        from huggingface_hub._local_folder import get_local_download_paths
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            partial = get_local_download_paths(root, "weights").incomplete_path("abc")
            partial.write_bytes(b"1234")
            files = {"weights": (10, "abc"), "config": (2, "xyz")}
            (root / "config").write_bytes(b"ok")
            self.assertEqual(downloaded_bytes(root, files), 6)
            (partial.parent / "old.other.incomplete").write_bytes(b"old")
            partial.rename(root / "weights")
            self.assertEqual(downloaded_bytes(root, files), 6)
            partial.write_bytes(b"123")
            self.assertEqual(downloaded_bytes(root, files), 6)

    def test_download_emits_measured_percentage_before_completion(self):
        from threading import Event
        from huggingface_hub._local_folder import get_local_download_paths
        from llm.model_setup import ensure_model_installed
        from llm.download_progress import FILES, TOTAL
        seen = Event()
        events = []
        def receive(event):
            events.append(event)
            if event.percent == 50:
                seen.set()
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            def transfer(**kwargs):
                part = get_local_download_paths(root, "model.safetensors").incomplete_path(FILES["model.safetensors"][1])
                # Use a small denominator to exercise the observer without real weights.
                part.write_bytes(b"x" * 50)
                self.assertTrue(seen.wait(5))
                part.rename(root / "model.safetensors")
                for name in ("config.json", "tokenizer.json", "tokenizer_config.json"):
                    (root / name).write_bytes(b"x")
            with patch("llm.download_progress.TOTAL", 100), patch("huggingface_hub.snapshot_download", transfer):
                ensure_model_installed(root, on_progress=receive)
        self.assertEqual(events[0].percent, 0)
        self.assertEqual(events[-1].percent, 100)
        self.assertEqual(events[-1].total, TOTAL)

    def test_observer_stops_on_error(self):
        events = []
        with TemporaryDirectory() as tmp, self.assertRaises(ValueError):
            with observe_download(Path(tmp), events.append):
                raise ValueError()
        self.assertEqual([e.percent for e in events], [0])

    def test_counts_finished_units(self):
        events = []
        it = measured(("one", "two"), 2, "Pages", events.append)
        self.assertEqual(next(it), "one")
        self.assertEqual(events[-1].percent, 0)
        self.assertEqual(list(it), ["two"])
        self.assertEqual([e.percent for e in events], [0, 50, 100])

    @patch("requests.get")
    def test_article_percentage_and_unknown_compressed_length(self, get):
        resp = get.return_value.__enter__.return_value
        parts = [b"<article>", b"news</article>"]
        resp.iter_content.return_value = parts
        for extra, expected in [({}, 100), ({"Content-Encoding": "gzip"}, None)]:
            resp.headers = {"Content-Type": "text/html", "Content-Length": str(sum(map(len, parts))), **extra}
            events = []
            extract_web("https://example.org", events.append)
            self.assertEqual(events[-2].percent, expected)
            self.assertEqual(events[-2].done, sum(map(len, parts)))
            self.assertIsNone(events[-1].percent)
