"""Install a separate CUDA environment for a source checkout on Windows or Linux."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import venv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", choices=("cu118", "cu124", "cu126"), default="cu124",
                        help="Official CUDA wheel family for the pinned PyTorch version")
    args = parser.parse_args()
    if sys.platform not in {"win32", "linux"} or sys.version_info[:2] != (3, 12):
        parser.error("Run with Python 3.12 on Windows or Linux, with a compatible NVIDIA driver.")
    root = Path(__file__).resolve().parents[1]
    target = root / ".venv-cuda"
    venv.EnvBuilder(with_pip=True).create(target)
    python = target / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    def run(*args):
        subprocess.run([str(python), *args], check=True, cwd=root)
    run("-m", "pip", "install", "--no-cache-dir", f"torch==2.6.0+{args.build}",
        "--index-url", f"https://download.pytorch.org/whl/{args.build}")
    run("-m", "pip", "install", "--no-cache-dir", "-r", "requirements.txt")
    run("-c", "import torch; assert torch.cuda.is_available(), 'No visible CUDA device'; "
        "print(torch.cuda.get_device_name(), torch.ones(1,device='cuda').item())")
    print(f"CUDA environment ready. Run {python} ui.py")


if __name__ == "__main__":
    main()
