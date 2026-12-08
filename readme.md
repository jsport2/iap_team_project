# Kanana Document Notes

Turn a document or a public article URL into Korean reading notes on your computer. Choose **General** for a topic-by-topic overview, **News** for events and figures, or **Paper** for a study's question, methods, and findings.

## Install the desktop prototype on Windows

The current desktop prototype runs from source. You need Python 3.12 with Tk support, an internet connection for setup, and enough free disk space for the model (about 4.65 GB) and Python packages.

1. On this repository's **Code** menu, choose **Download ZIP** and extract the archive. Open PowerShell in the folder containing `ui.py` and `requirements.txt`.
2. Create a virtual environment and install the application dependencies.

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. Install the model once using the command below. It places the weights, tokenizer, configuration, and license in the folder the app reads at startup.

### About the model

The prototype was built with Kakao's **Kanana 1.5 2.1B Instruct**. It uses the pretrained model locally to generate notes from the extracted text. The command pins the model revision so teammates can reproduce the same setup. [Official model and Apache 2.0 license](https://huggingface.co/kakaocorp/kanana-1.5-2.1b-instruct-2505/tree/7df4bc35ccd610e451809d7106e1c3cf82bfd44c)

```powershell
$env:KANANA_MODEL_DIR = Join-Path $env:LOCALAPPDATA 'KananaNotes\model'
.\.venv\Scripts\python.exe -c "import os; from huggingface_hub import snapshot_download; snapshot_download(repo_id='kakaocorp/kanana-1.5-2.1b-instruct-2505', revision='7df4bc35ccd610e451809d7106e1c3cf82bfd44c', local_dir=os.environ['KANANA_MODEL_DIR'], allow_patterns=['*.safetensors', '*.json', 'LICENSE', 'README.md'])"
```

If you already have the complete model, you can skip the download and set `KANANA_MODEL_DIR` to its folder before launching. The default Windows location is `%LOCALAPPDATA%\KananaNotes\model`.

## Open the app and summarize a source

From the same project folder, run:

```powershell
.\.venv\Scripts\python.exe ui.py
```

1. Click **Browse** to choose a TXT, Markdown, text-based PDF, DOCX, or HWPX file, or paste a public article URL.
2. Select **General**, **News**, or **Paper**, then click **Summarize**.
3. Read the Korean notes alongside the source title and any extraction warnings. Compare important names, dates, and figures with the original.

After setup, local documents can be processed offline. URLs require a network connection and readable static HTML. Scanned PDFs require OCR before import. For Hangul documents, use HWPX format. The separate `start_windows.cmd` launcher opens the command-line prototype.

## Planned one-click installation

The planned Windows release will package the setup steps above behind **Setup.exe**. Its installer will prepare the runtime, install the pinned Kanana model, and create a **Kanana Document Notes** shortcut. After installation, users will open that shortcut whenever they want to summarize a source. Until the installer is published, use the source setup above.

## Check the development setup

Run the desktop workflow tests in the same virtual environment:

```powershell
.\.venv\Scripts\python.exe -m unittest -v test_desktop
```

These tests use a stand-in for generation. To check the installed model itself, open a short text file in the desktop app and compare the generated Korean notes with the original passage.
