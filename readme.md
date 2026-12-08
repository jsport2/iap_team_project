# Kanana Document Notes

An AI programming team project for generating detailed, topic-organized notes from documents. Model inference runs on your computer.

## Run on Windows

1. Download the repository ZIP from **Code → Download ZIP** and extract it, or clone the repository.
2. Install Python 3 with the Windows Python launcher (or install uv).
3. Double-click **start_windows.cmd** in the extracted folder.
4. Enter a local PDF, TXT or Markdown path, or paste an HTTP(S) article URL. Press Enter. An empty input exits the app.

The first run installs the Python runtime and libraries. The first document triggers a download of about 4.65 GB of model files. Keep the terminal open. Later runs reuse the local cache. Local documents can be processed offline after setup. Reading URLs requires network access.

## Run with uv on other platforms

From the repository directory, run `uv run --python 3.12 app.py`. Alternatively, with Python 3.11 or 3.12, run `python -m pip install -r requirements.txt` and then `python app.py`.

## Model and output

The app uses Kakao's [Kanana 1.5 2.1B Instruct](https://huggingface.co/kakaocorp/kanana-1.5-2.1b-instruct-2505/tree/7df4bc35ccd610e451809d7106e1c3cf82bfd44c) under Apache 2.0. It splits long documents into 3,000-token sections and generates notes for each section in source order. Check generated facts and numbers against the source. Scanned PDFs need OCR before import. Web extraction supports publicly accessible static text.
