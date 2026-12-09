# Kanana Document Notes

A desktop reader for Korean summaries of files and public articles. Choose **General**, **News**, or **Paper**, then compare the generated notes with the extracted source. Kanana runs locally.

![The desktop workspace displaying a verified Korean summary on CUDA](docs/images/desktop.png)

## Download and install

Download one file for your computer from [GitHub Releases](https://github.com/jsport2/iap_team_project/releases/latest). Both installers include Python. Windows Setup automatically downloads and verifies its additional runtime files during installation. Download only the EXE yourself and keep the computer online during setup. Allow about 12 GB free for the runtime, model and temporary downloads.

| Computer | Installer | After downloading |
|---|---|---|
| Windows 10/11, 64-bit x86 | [Windows Setup.exe](https://github.com/jsport2/iap_team_project/releases/download/v1.2.0/KananaDocumentNotes-Setup.exe) | Double-click, finish Setup, then open **Kanana Document Notes** from Start. A desktop shortcut is optional. |
| Apple Silicon Mac, macOS 15+ | [macOS arm64.pkg](https://github.com/jsport2/iap_team_project/releases/download/v1.2.0/KananaDocumentNotes-macOS-arm64.pkg) | Double-click, follow Installer and open **Kanana Document Notes** from Applications. The installer may ask for administrator approval. |

**First launch:** Keep the app online for the one-time Kanana model download (about 4.65 GB, in addition to the installed runtime). The model is stored in `%LOCALAPPDATA%\KananaNotes\model` on Windows or `~/Library/Application Support/KananaNotes/model` on macOS. A complete existing model can be selected with `KANANA_MODEL_DIR`. Local files can then be summarized offline. Web articles still need internet access.

These installers do not carry a commercial publisher signature or Apple notarization. Windows SmartScreen or macOS Gatekeeper may show a warning, and managed computers may require IT approval. Verify the download against the [published SHA-256 hashes](https://github.com/jsport2/iap_team_project/releases/download/v1.2.0/SHA256SUMS.txt). The Mac package targets M-series Macs only. The Windows installer automatically uses a compatible NVIDIA GPU via CUDA 12.4. Keep your NVIDIA driver up to date. Apple Silicon uses Metal (MPS) when available. If no compatible GPU can run the model, the app uses CPU. The top-right indicator shows the compute device. Existing model files in the default location are reused when upgrading.

## Progress in the app

The progress bar tracks the current step. Model setup shows downloaded GB and the percentage of the pinned snapshot, including resumed downloads. Web articles show bytes when the response size is known. Documents show completed pages, blocks, sections or lines. During generation, the label identifies the current section or merge group and shows tokens used out of its maximum. A section can finish early. Opening a source or loading the model shows an animated bar until measurable work starts. A successful summary ends at 100%.

## Run a Windows source checkout

- **Desktop shortcut:** After preparing the environment, run `powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\create_desktop_shortcut.ps1` once from the repository root. Double-click **Kanana Document Notes** on the desktop to open just the app window. The shortcut targets the environment's `pythonw.exe` and prefers CUDA. Recreate it if you move the checkout or change environments.
- **Prepared source checkout:** Double-click [start_windows.cmd](start_windows.cmd). The launcher prefers a project-local CUDA environment, then a prepared CPU environment. [start_desktop.cmd](start_desktop.cmd) uses an existing environment without installing packages.
- **First launch:** A missing model triggers the pinned download (about 4.65 GB). The app reuses a complete local snapshot. Set `KANANA_MODEL_DIR` to an existing model directory, or use the default `%LOCALAPPDATA%\KananaNotes\model` on Windows. Model files are excluded from Git. [Kakao's model and license](https://huggingface.co/kakaocorp/kanana-1.5-2.1b-instruct-2505/tree/7df4bc35ccd610e451809d7106e1c3cf82bfd44c)

## CUDA on other machines

Use Python 3.12 with Tk, a compatible NVIDIA GPU/driver and enough free GPU memory for inference. The following creates a **separate** `.venv-cuda` in the repository. It leaves an existing CPU environment intact and checks a real CUDA tensor operation. The GPU model name is discovered at runtime.

```powershell
py -3.12 -m tools.setup_cuda --build cu124
.\start_windows.cmd
```

On Linux, run `python3.12 -m tools.setup_cuda --build cu124`, then `.venv-cuda/bin/python ui.py`. Choose a [PyTorch 2.6-supported build](https://pytorch.org/get-started/previous-versions/) matching your driver and GPU architecture. The helper supports cu118, cu124 and cu126. Hardware that requires a newer PyTorch release needs a separately tested dependency update.

The default `KANANA_DEVICE=auto` probes visible CUDA devices, then Metal, then CPU. Set `KANANA_DEVICE=mps` to explicitly request Metal. Set `KANANA_DEVICE=cpu` to force CPU, or use `cuda` or `cuda:1` to require a specific GPU. Explicit CUDA requests report an error when unavailable. The header identifies the selected device. CUDA inference uses FP16 and at most 4,096 tokens per formatted section, including output space. Longer sources are processed in multiple sections.

For a CPU-only source setup, create a Python 3.12 virtual environment, install `requirements.txt`, and run `python ui.py` in that environment.

## Read a document

1. Select a TXT, Markdown, text PDF, DOCX or HWPX file, or enter a public static HTML URL.
2. Choose a style and click **Summarize**. Progress and elapsed time appear under the button.
3. Read or copy the **Summary**. Open **Extracted source** to check names, numbers, dates and table rows. Models can omit qualifiers or introduce claims.

Try the [library announcement](examples/library-notice.txt). Check that the change is to the **closing time**, from **8 p.m. to 10 p.m.**, and applies **only to the second-floor reading room**.

The app reads top-level Word tables and warns about skipped nested tables and drawings. HWPX images, binary HWP, interactive web pages and built-in OCR are outside scope. Run OCR externally for image-only PDFs. In mixed PDFs the app lists pages without extractable text.

## Project map

| Location | Purpose |
|---|---|
| [desktop](desktop) · [ui.py](ui.py) | DPI-aware Tk workspace, progress, source comparison and launch entry point |
| [extractors](extractors) | File and HTML readers with ordered source locations |
| [preprocessing](preprocessing) | Token budgeting and chunking |
| [llm](llm) | Prompts, model setup, device selection and generation |
| [tests](tests) · [examples](examples) | Offline regression suite, optional real-model GUI test and benchmark fixture |
| [desktop/assets](desktop/assets) | App icon source (SVG) and Windows/Tk exports (ICO and PNG) |
| [tools](tools) · [docs](docs) | Shortcut and icon generation, CUDA setup, benchmarks, screenshots and verification notes |
| [build](build) · [.github/workflows](.github/workflows) | Windows installer sources and CI |
| [legacy](legacy) | Original command-line prototype |

## Verification

Run `python -m unittest discover -v -s tests` with the application dependencies installed. To include real inference, set `KANANA_LIVE_TEST=1` and configure the local model path before running the suite. The live test opens a hidden Tk window, reads a TXT, an HTML article from loopback, and a DOCX with a table.

[CPU and CUDA benchmark](docs/benchmark.md) · [Earlier quality checks](docs/verification.md) · [Desktop installer build](docs/installer.md)

## Contributors

[jsport2](https://github.com/jsport2) and [mintleaf0831](https://github.com/mintleaf0831). See the [development history](https://github.com/jsport2/iap_team_project/commits/main/).
