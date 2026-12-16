"""Install or check optional system Tesseract for deployments that use the CLI."""

import argparse
from hashlib import sha256
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

from app.core.ocr_runtime import DEFAULT_OCR_LANGUAGES, LOCAL_TESSDATA, tessdata_dir, tesseract_command


def installed_languages(command: str, data_dir: str | None) -> set[str]:
    if not shutil.which(command):
        return set()
    args = [command, "--list-langs"]
    if data_dir:
        args.extend(["--tessdata-dir", data_dir])
    result = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", check=True)
    return set(result.stdout.splitlines())


def install_windows(command: str, configured_data: str | None) -> None:
    if not shutil.which(command):
        winget = shutil.which("winget")
        if not winget:
            raise RuntimeError("WinGet is unavailable. Install Tesseract for Windows and rerun this script.")
        subprocess.run(
            [winget, "install", "--exact", "--id", "UB-Mannheim.TesseractOCR", "--source", "winget",
             "--silent", "--disable-interactivity", "--accept-package-agreements", "--accept-source-agreements"],
            check=True,
        )

    if configured_data:
        return

    LOCAL_TESSDATA.mkdir(parents=True, exist_ok=True)
    for lang in DEFAULT_OCR_LANGUAGES:
        destination = LOCAL_TESSDATA / f"{lang}.traineddata"
        if destination.is_file():
            continue
        source = f"https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/{lang}.traineddata"
        with urlopen(source, timeout=60) as response:
            data = response.read()
        with NamedTemporaryFile(dir=LOCAL_TESSDATA, delete=False) as temp:
            temp.write(data)
        Path(temp.name).replace(destination)


def install_debian(apt: str) -> None:
    prefix = []
    if os.geteuid() != 0:
        sudo = shutil.which("sudo")
        if not sudo:
            raise RuntimeError("Installing Debian/Ubuntu system packages requires root or sudo.")
        prefix = [sudo]
    subprocess.run([*prefix, apt, "update"], check=True)
    subprocess.run(
        [*prefix, apt, "install", "-y", "tesseract-ocr", *[f"tesseract-ocr-{lang}" for lang in DEFAULT_OCR_LANGUAGES]],
        check=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Check OCR without installing anything.")
    mode.add_argument("--best-vie", action="store_true", help="Download the verified Vietnamese best model only.")
    mode.add_argument("--with-python", action="store_true", help="Install Python dependencies before setting up OCR.")
    args = parser.parse_args()

    backend_dir = Path(__file__).resolve().parent
    if args.best_vie:
        target = LOCAL_TESSDATA.parent / "tessdata_best" / "vie.traineddata"
        digest = "b6b49293d95d0b6dbd8780174627e82c75be957b6f4ed9862155540d6b00bb45"
        if target.exists():
            if sha256(target.read_bytes()).hexdigest() != digest:
                parser.error(f"Existing model has a different checksum: {target}")
            return
        with urlopen("https://raw.githubusercontent.com/tesseract-ocr/tessdata_best/main/vie.traineddata",
                     timeout=60) as response:
            data = response.read()
        if sha256(data).hexdigest() != digest:
            parser.error("Unexpected Vietnamese model checksum")
        target.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=target.parent, delete=False) as temp:
            temp.write(data)
        Path(temp.name).replace(target)
        return
    try:
        if args.with_python:
            subprocess.run([sys.executable, "-m", "pip", "install", "-r", str(backend_dir / "requirements.txt")], check=True)

        from dotenv import dotenv_values

        env_file = dotenv_values(backend_dir / ".env")
        configured = os.environ.get("TESSERACT_CMD", env_file.get("TESSERACT_CMD")) or "tesseract"
        configured_data = os.environ.get("TESSDATA_PREFIX", env_file.get("TESSDATA_PREFIX"))
        command = tesseract_command(configured)
        required = set(DEFAULT_OCR_LANGUAGES)
        missing = required - installed_languages(command, tessdata_dir(configured_data))
        if missing and not args.check:
            if configured != "tesseract" and not shutil.which(command):
                raise RuntimeError("Fix TESSERACT_CMD on this machine and rerun the setup.")
            if configured_data and shutil.which(command):
                raise RuntimeError("Fix or clear TESSDATA_PREFIX on this machine before installing the default languages.")
            if os.name == "nt":
                install_windows(command, configured_data)
            elif sys.platform.startswith("linux") and (apt := shutil.which("apt-get")):
                install_debian(apt)
            else:
                raise RuntimeError("Install Tesseract with Vietnamese and English using your system package manager.")
            command = tesseract_command(configured)
            missing = required - installed_languages(command, tessdata_dir(configured_data))
        if missing:
            if not shutil.which(command):
                raise RuntimeError("Tesseract was not found. Install it or check TESSERACT_CMD.")
            raise RuntimeError(f"OCR language data is missing ({', '.join(sorted(missing))}). Check TESSDATA_PREFIX.")
    except ImportError as exc:
        raise SystemExit("Python dependencies are missing. Run: python setup_ocr.py --with-python") from exc
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc

    print("Tesseract is ready with Vietnamese (vie) and English (eng).")


if __name__ == "__main__":
    main()
