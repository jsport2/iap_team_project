# Windows installer

The `Windows installer` GitHub Actions workflow runs the offline tests on `windows-latest`, packages the Tk application with PyInstaller, compiles `KananaDocumentNotes-Setup.exe` with Inno Setup, and uploads the installer as a workflow artifact.

Run the workflow manually from **Actions → Windows installer → Run workflow** to make a test installer. Pushing a tag such as `v1.0.0` builds the same installer and attaches it to a GitHub Release.

The model is not embedded in Setup.exe. It is downloaded to the user's writable local application-data folder on first launch.
