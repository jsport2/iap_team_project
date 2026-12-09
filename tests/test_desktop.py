"""Offline checks for the desktop prototype. Run with python -m unittest test_desktop."""

from pathlib import Path
from io import BytesIO
from base64 import b64decode
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch
from zipfile import ZipFile

from docx import Document as WordDocument
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from extractors import readers as extraction
from llm import summarizer as processing
from desktop import window as ui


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
        table.cell(0, 0).text = "24 students"
        word.save(path)
        doc = extraction.extract_word(path)
        self.assertEqual(doc.blocks[-2:], [extraction.TextBlock("24 people", "paragraph 3"),
                                          extraction.TextBlock("24 students", "table 1, row 1")])
        self.assertEqual(doc.warnings, [])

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

    def test_word_table_order_and_merged_cells(self):
        path = self.root / "results.docx"
        word = WordDocument()
        word.add_paragraph("Before")
        table = word.add_table(rows=2, cols=2)
        table.cell(0, 0).merge(table.cell(0, 1)).text = "Participants"
        table.cell(1, 0).text, table.cell(1, 1).text = "Group A", "24"
        word.add_paragraph("After")
        word.save(path)
        blocks = extraction.extract_document(str(path)).blocks
        self.assertEqual([b.text for b in blocks], ["Before", "Participants", "Group A | 24", "After"])
        self.assertEqual(blocks[2].location, "table 1, row 2")

    def test_skipped_nested_table_and_drawing_warn_without_losing_body(self):
        word = WordDocument()
        word.add_paragraph("Visible result")
        cell = word.add_table(rows=1, cols=1).cell(0, 0)
        cell.text = "Top-level value"
        cell.add_table(rows=1, cols=1).cell(0, 0).text = "Nested detail"
        pixel = b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aaggAAAAASUVORK5CYII=")
        word.add_picture(BytesIO(pixel))
        path = self.root / "mixed.docx"
        word.save(path)
        document = extraction.extract_document(str(path))
        self.assertEqual([b.text for b in document.blocks], ["Visible result", "Top-level value"])
        self.assertTrue(any("Nested DOCX tables" in w for w in document.warnings))
        self.assertTrue(any("images and charts" in w for w in document.warnings))

    def test_image_only_pdf_and_searchable_text_layer(self):
        from pypdf.generic import NumberObject
        path = self.root / "scan.pdf"
        writer = PdfWriter()
        page = writer.add_blank_page(200, 200)
        image = DecodedStreamObject()
        for key, value in {"Type": "XObject", "Subtype": "Image", "ColorSpace": "DeviceGray"}.items():
            image[NameObject("/" + key)] = NameObject("/" + value)
        for key, value in {"Width": 2, "Height": 2, "BitsPerComponent": 8}.items():
            image[NameObject("/" + key)] = NumberObject(value)
        image.set_data(bytes([0, 255, 255, 0]))
        font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                                 NameObject("/Subtype"): NameObject("/Type1"),
                                 NameObject("/BaseFont"): NameObject("/Helvetica")})
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/XObject"): DictionaryObject({NameObject("/Scan"): writer._add_object(image)}),
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
        stream = DecodedStreamObject()
        draw = b"q 100 0 0 100 0 0 cm /Scan Do Q\n"
        stream.set_data(draw)
        page[NameObject("/Contents")] = writer._add_object(stream)
        writer.write(path)
        with patch.object(ui, "load_local_model") as load:
            with self.assertRaisesRegex(ValueError, "external OCR"):
                ui.process_request(str(path), "news", self.root, {})
            load.assert_not_called()
        # Simulate the invisible, selectable text that external OCR software adds.
        stream.set_data(draw + b"BT /F1 12 Tf 3 Tr 10 80 Td (24 students) Tj ET")
        writer.write(path)
        document = extraction.extract_document(str(path))
        self.assertEqual(document.blocks, [extraction.TextBlock("24 students", "page 1")])
        self.assertEqual(document.warnings, [])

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

    @patch("requests.get")
    def test_article_with_divs_breaks_and_inline_formatting(self, get):
        response = get.return_value.__enter__.return_value
        response.headers = {"Content-Type": "text/html"}
        response.iter_content.return_value = [
            b"<main><div>Decem<b>ber</b> 10<br/>Floor 2</div><ul><li>8 to 10</li></ul>"
            b"<div hidden>Ignore</div><aside>Menu</aside></main>"]
        doc = extraction.extract_web("https://example.org")
        self.assertEqual([b.text for b in doc.blocks], ["December 10", "Floor 2", "8 to 10"])


class FakeTokenizer:
    def apply_chat_template(self, messages, **kwargs):
        return list(range(sum(len(m["content"]) for m in messages)))


class PipelineTests(unittest.TestCase):
    def test_many_blocks_need_few_template_calls(self):
        tokenizer = MagicMock(wraps=FakeTokenizer())
        blocks = [extraction.TextBlock("fact", str(i)) for i in range(200)]
        chunks = processing.chunk_blocks(blocks, tokenizer, "general", 2048, 384)
        self.assertEqual(chunks, ["\n\n".join(["fact"] * 200)])
        self.assertLess(tokenizer.apply_chat_template.call_count, 15)

    def test_mixed_short_and_long_blocks_preserve_order_and_fit(self):
        tokenizer = FakeTokenizer()
        texts = ["First", "한😀글" * 450, "Last"]
        chunks = processing.chunk_blocks(
            [extraction.TextBlock(s, str(i)) for i, s in enumerate(texts)], tokenizer, "news", 640, 100)
        self.assertEqual("".join(chunks).replace("\n\n", ""), "".join(texts))
        for chunk in chunks:
            self.assertLessEqual(len(tokenizer.apply_chat_template(processing.build_messages(chunk, "news"))) + 100, 640)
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
        displayed = window.insert.call_args.args[1]
        self.assertIn("Empty page 2\n\nSummary\nFinal paragraph", displayed)
        self.assertIn("no Korean syllables", displayed)
        ui.show_result(window, doc, "요약 결과")
        self.assertNotIn("Output language", window.insert.call_args.args[1])


if __name__ == "__main__":
    unittest.main()
