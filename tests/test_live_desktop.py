"""Opt-in desktop smoke test using real Tk, local HTTP, and locally installed weights."""

import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep
import unittest


@unittest.skipUnless(os.environ.get("KANANA_LIVE_TEST") == "1", "requires a local Kanana model and Tk")
class LiveDesktopTest(unittest.TestCase):
    def test_file_article_and_paper(self):
        import tkinter as tk
        from docx import Document as WordDocument
        from desktop.window import build_window

        class QuietHandler(SimpleHTTPRequestHandler):
            def log_message(self, *args):
                pass

        with TemporaryDirectory(dir=Path(__file__).parent) as directory:
            folder = Path(directory)
            notice = ("On December 10, the campus library will extend its closing time from "
                      "8 p.m. to 10 p.m. for final exams. The new hours apply only to the "
                      "second-floor reading room.")
            (folder / "notice.txt").write_text(notice, encoding="utf-8")
            html = ('<html><head><meta charset="utf-8"></head><body><article><h1>Library notice</h1>'
                    '<div>12월 10일부터 기말고사 기간에 도서관 2층 열람실의 마감 시간을 '
                    '오후 8시에서 오후 10시로 연장합니다.</div><div>다른 층의 운영 시간은 그대로입니다.'
                    '</div></article><footer>Navigation</footer></body></html>')
            (folder / "notice.html").write_text(html, encoding="utf-8")
            paper = WordDocument()
            paper.add_paragraph("A pilot compared two reading interfaces with 24 students.")
            table = paper.add_table(rows=2, cols=2)
            table.cell(0, 0).text, table.cell(0, 1).text = "Interface", "Median time"
            table.cell(1, 0).text, table.cell(1, 1).text = "B", "12 minutes"
            paper.add_paragraph("The trial measured completion time only, not comprehension.")
            paper.save(folder / "paper.docx")
            server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=directory))
            Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            root = tk.Tk()
            root.withdraw()
            self.addCleanup(root.destroy)
            file_box, url_box, style, button, status, output, tabs, source_widget = build_window(root)
            def descendants(widget):
                for child in widget.winfo_children():
                    yield child
                    yield from descendants(child)
            meter = next(w for w in descendants(root) if w.winfo_name() == "progressbar")
            caption = next(w for w in descendants(root) if w.winfo_name() == "progresscaption")
            # Validate error recovery and drive the very same button as a reader.
            button.invoke()
            self.assertIn("Choose one", status.get())
            for kind, field, value, choice in [
                ("file", file_box, str(folder / "notice.txt"), "news"),
                ("url", url_box, f"http://127.0.0.1:{server.server_port}/notice.html", "news"),
                ("paper", file_box, str(folder / "paper.docx"), "paper"),
            ]:
                style.set(choice)
                field.insert(0, value)
                start = monotonic()
                button.invoke()
                self.assertTrue(button.instate(["disabled"]))
                saw_generation = False
                while button.instate(["disabled"]) and monotonic() - start < 600:
                    root.update()
                    saw_generation |= "max output tokens" in str(caption.cget("text"))
                    sleep(0.03)
                self.assertEqual(status.get(), "Done", msg=status.get())
                self.assertTrue(saw_generation)
                self.assertEqual(float(meter["value"]), 100)
                self.assertIn("100%", caption.cget("text"))
                text = output.get("1.0", "end-1c")
                notes = text.split("\n\nSummary\n", 1)[1].strip()
                self.assertTrue(notes)
                self.assertNotIn("<source>", notes)
                print(f"\n{kind} ({monotonic() - start:.1f} s)\n{notes}", flush=True)
                tabs.select(1)
                root.update()
                source = source_widget.get("1.0", "end-1c")
                expected = {"file": "second-floor", "url": "다른 층", "paper": "[table 1, row 2] B | 12 minutes"}
                self.assertIn(expected[kind], source)
                field.delete(0, "end")


if __name__ == "__main__":
    unittest.main()
