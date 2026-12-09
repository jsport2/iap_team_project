# Installer build and verification

The GitHub Actions **Desktop installers** workflow builds on Windows x64 and macOS 15 arm64. PyInstaller creates a windowed application with the runtime and icon. Inno Setup produces a per-user Windows EXE. Apple's pkgbuild produces a PKG for Applications. The model weights are downloaded on first launch.

CI runs the unit tests, installs the actual package in each disposable runner and starts the installed executable with an offline, deterministic Llama test fixture. Both checks must succeed for the release job to publish the two installers and SHA256SUMS.txt. A normal main push or pull request builds artifacts without publishing. For this first release, a main commit beginning with `Release v1.0.0 ` requests publication. The workflow also accepts the matching version tag. Future releases must update the version in the installer, bundle, workflow and download links together.
