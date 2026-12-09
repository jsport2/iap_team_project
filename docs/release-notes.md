# Kanana Document Notes 1.0.0

Download **one** installer under Assets. No Python installation, source checkout, or command line is required.

- **Windows 10/11 x64:** Run `KananaDocumentNotes-Setup.exe`. Open Kanana Document Notes from Start or the optional desktop shortcut.
- **macOS 15 or later on Apple Silicon (M-series):** Open `KananaDocumentNotes-macOS-arm64.pkg`. Follow Installer, then open Kanana Document Notes in Applications. Installation may request administrator approval. Intel Macs are not supported by this package.

The single installer includes the application, icon, Python runtime, CPU PyTorch and readers. First launch needs internet access to download the pinned Kakao Kanana weights (about 4.65 GB). Allow extra disk space for the application and download. Local-file summarization then works offline. These community builds do not have a commercial publisher signature or Apple notarization, so OS or organization policy may block them. Only obtain them from this repository. SHA256SUMS.txt lists the hashes of the two installers.

Both packages are installed and checked on their native OS before publication. The packaged test opens the real Tk interface and uses a small, offline Llama fixture to exercise tokenization and generation. It is a packaging check, not a Kanana quality evaluation.
