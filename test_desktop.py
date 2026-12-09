"""Offline checks for the desktop prototype. Run with python -m unittest test_desktop."""

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch
from zipfile import ZipFile

from docx import Document as WordDocument
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

import text_extraction as extraction
import text_processing as processing
import ui


class ReaderTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_text_and_word(self):
        for ext in ("txt", "md"):
            path = self.root / f"my notes.{ext}"
            path.write_text("First\n\n24 people", encoding="utf-8-sig")
            doc = extraction.extract_document(str(path))
            self.assertEqual(doc.blocks[-1], extraction.TextBlock("24 people", "line 3"))
        path = self.root / "my notes.docx"
        word = WordDocument()
        word.add_heading("Results")
        word.add_paragraph("")
        word.add_paragraph("24 people")
        table = word.add_table(rows=1, cols=1)
        table.cell(0, 0).text = "Table value that is intentionally not extracted"
        word.save(path)
        doc = extraction.extract_word(path)
        self.assertEqual(doc.blocks[-1], extraction.TextBlock("24 people", "paragraph 3"))
        self.assertIn("DOCX tables", doc.warnings[0])

    def test_hwpx_sections_and_runs(self):
        path = self.root / "paper.hwpx"
        with ZipFile(path, "w") as file:
            for number in (10, 2):
                xml = (f'<root xmlns:h="urn:hwpx"><h:p><h:run><h:t>&#54620;</h:t></h:run>'
                       f'<h:run><h:t>&#44544; {number}</h:t></h:run></h:p></root>')
                file.writestr(f"Contents/section{number}.xml", xml)
            file.writestr("BinData/image1.png", b"not-a-real-image")
        doc = extraction.extract_document(str(path))
        self.assertEqual([b.text for b in doc.blocks], ["\ud55c\uae00 2", "\ud55c\uae00 10"])
        self.assertIn("HWPX embedded images", doc.warnings[0])

    def test_pdf_page_numbers_and_scans(self):
        path = self.root / "paper.pdf"
        writer = PdfWriter()
        for text in ("First", "", "Last"):
            page = writer.add_blank_page(200, 200)
            if text:
                font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                                         NameObject("/Subtype"): NameObject("/Type1"),
                                         NameObject("/BaseFont"): NameObject("/Helvetica")})
                page[NameObject("/Resources")] = DictionaryObject({
                    NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
                stream = DecodedStreamObject()
                stream.set_data(f"BT /F1 12 Tf 10 80 Td ({text}) Tj ET".encode())
                page[NameObject("/Contents")] = stream
        writer.write(path)
        doc = extraction.extract_document(str(path))
        self.assertEqual([(b.text, b.location) for b in doc.blocks], [("First", "page 1"), ("Last", "page 3")])
        self.assertIn("page 2", doc.warnings[0])
        writer = PdfWriter()
        writer.add_blank_page(200, 200)
        writer.write(path)
        with patch.object(ui, "load_local_model") as load:
            with self.assertRaisesRegex(ValueError, "Scanned"):
                ui.process_request(str(path), "general", self.root, {})
            load.assert_not_called()

    @patch("requests.get")
    def test_html(self, get):
        response = get.return_value.__enter__.return_value
        response.headers = {"Content-Type": "text/html"}
        response.iter_content.return_value = [
            b"<article><h1>News</h1><p>24 people</p><footer><p>Ignore me</p></footer></article>"]
        doc = extraction.extract_document("https://example.org/news")
        self.assertEqual((doc.title, [b.text for b in doc.blocks]), ("News", ["News", "24 people"]))


class FakeTokenizer:
    def apply_chat_template(self, messages, **kwargs):
        return list(range(sum(len(m["content"]) for m in messages)))


class PipelineTests(unittest.TestCase):
    def test_chunking_preserves_final_text_and_budget(self):
        tokenizer = FakeTokenizer()
        blocks = [extraction.TextBlock("x" * 1800 + " Final finding", "page 1")]
        chunks = processing.chunk_blocks(blocks, tokenizer, "paper", 640, 100)
        self.assertGreater(len(chunks), 1)
        self.assertEqual("".join(chunks), blocks[0].text)
        for chunk in chunks:
            ids = tokenizer.apply_chat_template(processing.build_messages(chunk, "paper"))
            self.assertLessEqual(len(ids) + 100, 640)

    def test_ui_request_pipeline_and_model_reuse(self):
        source = "example file.txt"
        cache, directory = {}, Path("local-model")
        doc = extraction.Document(source, source, [extraction.TextBlock("x" * 1300 + " FINAL", "line 1")], [])
        model = SimpleNamespace(config=SimpleNamespace(max_position_embeddings=650))
        def fake_generate(messages, *_):
            return "FINAL" if "FINAL" in messages[-1]["content"] else "other"
        with patch.object(ui, "extract_document", return_value=doc), \
             patch.object(ui, "load_local_model", return_value=(FakeTokenizer(), model)) as load, \
             patch.object(processing, "generate_notes", side_effect=fake_generate) as generate:
            for _ in range(2):
                self.assertEqual(ui.process_request(source, "general", directory, cache)[1], "FINAL")
            load.assert_called_once_with(directory)
            self.assertGreater(generate.call_count, 2)
        self.assertEqual(ui.select_source(source, ""), source)
        for inputs in [("", ""), (source, "https://example.org"), ("", "bad URL")]:
            with self.assertRaises(ValueError):
                ui.select_source(*inputs)

    def test_decode_only_new_tokens(self):
        tokenizer, model = MagicMock(), MagicMock()
        prompt = tokenizer.apply_chat_template.return_value.to.return_value
        prompt.shape = (1, 3)
        model.generate.return_value = [[1, 2, 3, 91, 92]]
        tokenizer.decode.return_value = "Summary"
        with patch.dict("sys.modules", {"torch": MagicMock()}):
            self.assertEqual(processing.generate_notes([], tokenizer, model, 8), "Summary")
        tokenizer.decode.assert_called_once_with([91, 92], skip_special_tokens=True)

    def test_missing_model_and_display(self):
        with self.assertRaisesRegex(FileNotFoundError, "KANANA_MODEL_DIR"):
            processing.load_local_model(Path("missing-model-for-offline-test"))
        window = MagicMock()
        doc = extraction.Document("Paper", "paper.pdf", [extraction.TextBlock("Text", "page 1")], ["Empty page 2"])
        ui.show_result(window, doc, "Final paragraph")
        self.assertIn("Empty page 2\n\nSummary\nFinal paragraph", window.insert.call_args.args[1])


if __name__ == "__main__":
    unittest.main()
