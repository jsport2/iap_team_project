"""Move large frozen DLLs into hash-pinned downloads for the one-file Windows Setup."""
from hashlib import file_digest
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist" / "KananaDocumentNotes"
RELEASE = ROOT / "release"
BASE = "https://github.com/jsport2/iap_team_project/releases/download/v1.1.0"


def main():
    RELEASE.mkdir(exist_ok=True)
    large = sorted((p for p in DIST.rglob("*.dll") if p.stat().st_size >= 64 * 1024**2),
                   key=lambda p: p.relative_to(DIST).as_posix())
    if not any(p.name.lower() == "torch_cuda.dll" for p in large):
        raise RuntimeError("Missing CUDA-enabled PyTorch in the frozen application")
    groups = []
    size = 0
    for p in large:
        n = p.stat().st_size
        if not groups or size + n > 1500 * 1024**2:
            groups.append([])
            size = 0
        groups[-1].append(p)
        size += n
    entries = []
    for index, group in enumerate(groups, 1):
        name = f"Windows-runtime-{index}.zip"
        archive = RELEASE / name
        size = sum(p.stat().st_size for p in group)
        with ZipFile(archive, "w", compression=ZIP_DEFLATED, compresslevel=3) as z:
            for p in group:
                z.write(p, p.relative_to(DIST).as_posix())
        with archive.open("rb") as f:
            digest = file_digest(f, "sha256").hexdigest()
        for p in group:
            p.unlink()  # Generated frozen output only. Each DLL is now in the installer archive.
        fields = (f'DestDir: "{{app}}"; ExternalSize: {size}; Hash: "{digest}"; '
                  'Flags: external ignoreversion extractarchive recursesubdirs createallsubdirs')
        local = f"LocalPart('{name}')"
        entries += [f'Source: "{{src}}\\{name}"; {fields}; Check: {local}',
                    f'Source: "{BASE}/{name}"; DestName: "{name}"; {fields} download; Check: not {local}']
    (ROOT / "build" / "runtime-files.iss").write_text("\n".join(entries) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
