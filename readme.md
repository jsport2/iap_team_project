# Kanana Document Notes

Generate reading notes from a document or public article URL on your computer. The app requests Korean output, though the model can respond in the source language. Choose **General** for a topic-by-topic overview, **News** for events and figures, or **Paper** for a study's question, methods, and findings.

[Install on Windows](#install-on-windows) · [Try the demo](#try-the-demo) · [How it works](#how-it-works) · [Run tests](#check-the-development-setup)

## Choose a reading style

The style controls what the model looks for, independently of the file format. For example, you can use **news** for a PDF announcement or **paper** for an online research article.

| Style | What to look for in the Korean notes |
| --- | --- |
| General | Main topics and the facts that support each one |
| News | What happened, who was involved, dates and figures |
| Paper | Research question, methods, findings and any limitations the authors state |

## Install on Windows

For normal Windows users, use the release installer instead of the source ZIP:

1. Download **KananaDocumentNotes-Setup.exe** from the repository's GitHub Releases page.
2. Run the installer. Python is bundled with the application, so a separate Python installation or virtual environment is not required.
3. Launch **Kanana Document Notes** from the Start menu or optional desktop shortcut.
4. On the first launch, the app checks `%LOCALAPPDATA%\KananaNotes\model`. If the pinned Kanana model is missing, it downloads the required model files automatically (about 4.65 GB). Keep the app open and connected to the internet until setup finishes.
5. After the first model download, local documents can be summarized offline. Article URLs still require internet access.

The automatic download uses Kakao's **Kanana 1.5 2.1B Instruct** at revision `7df4bc35ccd610e451809d7106e1c3cf82bfd44c`. [Official model and Apache 2.0 license](https://huggingface.co/kakaocorp/kanana-1.5-2.1b-instruct-2505/tree/7df4bc35ccd610e451809d7106e1c3cf82bfd44c)

If model setup fails because the connection was interrupted, relaunch the app and choose **Retry model setup**. Existing complete model files are reused.

### Run from source for development

Developers can still run the project from source:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe ui.py
```

`start_windows.cmd` remains available for source checkouts.

## Open the app and summarize a source

1. Click **Browse** to choose a TXT, Markdown, text-based PDF, DOCX, or HWPX file, or paste a public article URL.
2. Select **General**, **News**, or **Paper**, then click **Summarize**.
3. The status shows model loading, the current section, and merging when needed. Read the result in **Notes**. Switch to **Extracted source** to check names, actions, dates, units, and limits against the original text blocks. The location labels identify pages, paragraphs, or DOCX table rows. They describe where source text was extracted and do not certify individual generated claims.

After setup, local documents can be processed offline. URLs require a network connection and readable static HTML. Scanned PDFs require OCR before import. For Hangul documents, use HWPX format; binary `.hwp` files are not supported.

## Current scope and limitations

The implemented desktop workflow supports TXT, Markdown, text-based PDF, DOCX, HWPX, and public static HTML articles. General, News, and Paper are prompt styles and can be used with any supported source type.

Current limitations are explicit:

- The app does not run OCR. For an image-only PDF, first apply OCR in another tool and save a searchable PDF with a selectable text layer. In a mixed PDF, the app summarizes pages with extractable text and lists the skipped page numbers.
- DOCX extraction includes body paragraphs and top-level table rows. The reader warns when it detects nested tables or drawings whose contents it skips.
- HWPX extraction reads paragraph text from section XML. Embedded images and charts are not summarized; detected embedded binary content produces a warning.
- Binary `.hwp` files are not supported.
- The model is instructed to answer in Korean, but the pretrained model may still answer in another language or introduce factual mistakes. Important names, dates, quantities, and actions should be checked against the source.
- The Windows installer packages the Python runtime and application dependencies. The Kanana model is intentionally downloaded on first launch instead of being embedded in the installer, because the model is about 4.65 GB.

## Try the demo

Save the following fictional announcement as a UTF-8 file named `demo.txt`. Choose **Browse**, select the file, set **Style** to **news**, and click **Summarize**.

> On December 10, the campus library will extend its closing time from 8 p.m. to 10 p.m. for final exams. The new hours apply only to the second-floor reading room.

Check whether the notes preserve December 10, the change from 8 p.m. to 10 p.m., and the second-floor restriction. A summary that extends the hours for the entire library changes the meaning.

### Observed output and limitations

In one CPU run, the model returned this English text despite the Korean instruction.

> Event: Campus Library Extension Hours  
> Participants: Students, Library Staff  
> Dates: December 10  
> Details: The second-floor reading room at the campus library will open one hour later, from 8 p.m. to 10 p.m., to accommodate final exams.

The model kept the date, location and clock times but confused opening with closing and described a two-hour extension as one hour. It also inferred participants. Compare the action and the change in quantity with the source before using generated notes.

This run took 41.7 seconds on Windows with Python 3.12.11 and an AMD Ryzen 9 8945HS CPU. Timing covers one call to `ui.process_request` with an empty model cache, including loading and generation. The weights were already on disk.

A second run used a Korean version of the notice that explicitly stated that other floors kept their regular hours. The model answered in Korean and preserved December 10, the second-floor location, the change from 8 p.m. to 10 p.m. and the exception for other floors. This separate cold run took 45.4 seconds. These two examples illustrate individual outcomes and do not establish an accuracy rate.

### December 9 desktop verification after the prompt and reader changes

The live test exercised the Tk input fields, submit button, background worker, summary display, and source tab. It used the pinned model on Windows with Python 3.12.16, PyTorch 2.6.0 (CPU), and an AMD Ryzen 9 7945HX. The model files were already on disk. The first request loaded the model and the others reused it.

| Input | Time | Comparison with the source |
| --- | ---: | --- |
| English library notice, TXT | 36.5 s | Korean output retained December 10, the change in closing time from 8 to 10, and the second-floor restriction. It omitted the explicit p.m. qualifier and the exam context. |
| Korean library notice, HTML over local HTTP | 27.5 s | Korean output retained the exam context, date, evening hours, second floor, and unchanged hours on other floors. |
| English pilot study, DOCX with a table | 46.0 s | Korean output retained the 24 students, the 12-minute median for interface B, and the distinction between completion time and comprehension. It named the other interface “A” even though the source did not. |

All 12 offline checks and the live desktop test passed. Completion of the workflow does not establish factual accuracy. The HTML test used loopback and did not test external news sites.

In a separate chunking benchmark, 200 short paragraphs produced the same single passage using the pinned tokenizer, identical news instructions, an 8,192-token context, and a 384-token output budget. Against commit `0f22f60`, template calls fell from 201 to 10. Median preprocessing time over three runs fell from 0.298 to 0.009 seconds. These timings exclude model loading and generation.

After integrating upstream commit `f171ea3`, all 14 offline tests and the live desktop test passed on the same machine. The added checks distinguish image-only PDFs from PDFs with a searchable text layer and verify that skipped Word drawings and nested tables produce warnings while top-level table values remain available. Both Windows launchers opened the GUI with the existing team environment. The live run took 41.5 seconds for TXT, 29.2 seconds for loopback HTML, and 54.3 seconds for DOCX. The DOCX summary preserved the median of 12 minutes and still inferred the label “A” for the unnamed interface.

## How it works

```mermaid
flowchart TD
    A[File or article URL] --> B[Extract ordered text blocks]
    B --> C[Count tokens with the chat template]
    C --> D{Fits with room for output?}
    D -->|Yes| E[Generate Korean notes]
    D -->|No| F[Split into passages and generate section notes]
    F --> G[Combine notes in groups that fit]
    E --> H[Display title, warnings and notes]
    G --> H
```

The desktop app loads the tokenizer and weights once per session. It uses CUDA when available and otherwise runs on the CPU. The tokenizer counts the style instructions and source text together. Each generation reserves up to 384 new tokens. Sampling is disabled, and the decoder returns only the newly generated tokens. If another merge pass cannot reduce the number of sections, the app displays the remaining notes in order.

## Project structure

| File | Responsibility |
| --- | --- |
| [ui.py](ui.py) | Desktop entry point, input validation, background processing and results |
| [text_extraction.py](text_extraction.py) | File and web readers, ordered text blocks and source locations |
| [text_processing.py](text_processing.py) | Local model loading, style prompts, token budgets, generation and merging |
| [model_setup.py](model_setup.py) | First-run model detection and pinned model download |
| [requirements.txt](requirements.txt) | Runtime Python package versions |
| [requirements-build.txt](requirements-build.txt) | Windows packaging dependencies |
| [build/kanana_notes.spec](build/kanana_notes.spec) | PyInstaller desktop executable definition |
| [build/installer.iss](build/installer.iss) | Inno Setup definition for Setup.exe |
| [.github/workflows/windows-installer.yml](.github/workflows/windows-installer.yml) | Windows tests, executable packaging and installer artifact/release build |
| [test_desktop.py](test_desktop.py) | Reader and processing tests with local fixtures |
| [test_model_setup.py](test_model_setup.py) | Offline checks for first-run model installation logic |
| [start_windows.cmd](start_windows.cmd) | Source-checkout Windows helper |
| [app.py](app.py) | Earlier command-line prototype retained for reference |

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Model folder missing | Confirm that the folder contains the weights and configuration files directly. If using a custom path, set `KANANA_MODEL_DIR` in the same PowerShell window before launching. |
| Chat template error | Check that `tokenizer_config.json` is present alongside `tokenizer.json`. Rerun the pinned download above to restore missing files, then restart the app. |
| Empty article or unreadable pages | Use a static HTML article under 8 MiB or a PDF with selectable text. Review page warnings before relying on the result. |
| Missing table, image or chart details | Top-level DOCX tables are read in order. Check the warnings for skipped nested tables and drawings in Word documents, or embedded content in HWPX. Inspect these items in the original. |

## Build the Windows installer

The `Windows installer` GitHub Actions workflow runs the offline tests on `windows-latest`, packages the Tk application with PyInstaller, compiles `KananaDocumentNotes-Setup.exe` with Inno Setup, and uploads the installer as a workflow artifact.

Run the workflow manually from **Actions → Windows installer → Run workflow** to make a test installer. Pushing a tag such as `v1.0.0` builds the same installer and attaches it to a GitHub Release.

The model is not embedded in Setup.exe. It is downloaded to the user's writable local application-data folder on first launch.

## Check the development setup

Run the desktop workflow tests in the same virtual environment:

```powershell
.\.venv\Scripts\python.exe -m unittest -v test_desktop test_model_setup
```

These offline tests cover format parsing, document order, token budgets, and the UI request workflow. Model generation is simulated. To exercise the real Tk controls and installed weights, run the optional test below with the same model directory configured as for the desktop app. The test opens a hidden window and submits an English text file, a Korean HTML article served on loopback, and a short English DOCX paper with a results table. It prints the three summaries for factual review.

```powershell
$env:KANANA_LIVE_TEST = '1'
.\.venv\Scripts\python.exe -m unittest -v test_live_desktop
Remove-Item Env:KANANA_LIVE_TEST
```

## Contributors

The [commit history](https://github.com/jsport2/iap_team_project/commits/main/) records the work behind the desktop prototype.

- [jsport2](https://github.com/jsport2) implemented desktop document extraction and local summarization.
- [mintleaf0831](https://github.com/mintleaf0831) contributed the CLI prototype, module interfaces, environment setup and documentation.
