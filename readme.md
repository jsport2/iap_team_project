# Kanana Document Notes

An AI programming team project for generating detailed, topic-organized notes from documents. Model inference runs on your computer.

## Run the development build on Windows

Before starting the app, set `KANANA_MODEL_DIR` to a local Transformers model folder containing the weights, configuration, and tokenizer. The default Windows location is `%LOCALAPPDATA%\KananaNotes\model`. The planned installer will populate that folder.

1. Download the repository ZIP from **Code → Download ZIP** and extract it, or clone the repository.
2. Install Python 3 with the Windows Python launcher (or install uv).
3. Double-click **start_windows.cmd** in the extracted folder.
4. Enter a local PDF, TXT or Markdown path, or paste an HTTP(S) article URL. Press Enter. An empty input exits the app.

The development launcher sets up the Python runtime and libraries. Model loading is local-only. Local documents can be processed offline after setup. Reading URLs requires network access.

## Run with uv on other platforms

From the repository directory, run `uv run --python 3.12 app.py`. Alternatively, with Python 3.11 or 3.12, run `python -m pip install -r requirements.txt` and then `python app.py`.

## Desktop prototype

For the desktop prototype, install the dependencies with `python -m pip install -r requirements.txt`, configure the same local model directory, and run `python ui.py` with a Python installation that includes Tk. Choose a local TXT, Markdown, text PDF, DOCX, or HWPX document, or enter a static HTML article URL. Select General, News, or Paper to generate Korean notes. The desktop reader covers Word body paragraphs and HWPX section paragraphs. It skips images, does not perform OCR, and does not support binary HWP. The Windows launcher still starts the original CLI.

Run `python -m unittest -v test_desktop` for offline extraction and summary workflow checks. These tests use a stand-in for model generation. To check real Korean output, run the desktop app with an installed model and compare a short summary with its source.

## Model and output

The previous prototype used Kakao's [Kanana 1.5 2.1B Instruct](https://huggingface.co/kakaocorp/kanana-1.5-2.1b-instruct-2505/tree/7df4bc35ccd610e451809d7106e1c3cf82bfd44c) under Apache 2.0. The CLI splits long documents into 3,000-token sections. The desktop app uses the installed model's context limit, counts formatted input tokens, and reserves room for generated notes. Check generated facts and numbers against the source.
