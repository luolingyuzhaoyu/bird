"""One-click installer for the bird ROI module."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent


def run_command(cmd: list[str]) -> None:
    print(f"[RUN] {' '.join(cmd)}")
    subprocess.run(cmd, check=True)


def install_packages() -> None:
    packages = [
        "onnxruntime>=1.16",
        "opencv-python-headless>=4.8",
        "numpy>=1.24",
        "Pillow>=10.0",
    ]
    run_command([sys.executable, "-m", "pip", "install", "--upgrade", "pip"])
    run_command([sys.executable, "-m", "pip", "install", *packages])


def is_model_usable(model_path: Path) -> bool:
    if not model_path.exists() or model_path.stat().st_size == 0:
        return False
    sys.path.insert(0, str(PROJECT_ROOT))
    try:
        from core.bird_detector import BirdDetector

        _ = BirdDetector(str(model_path))
        return True
    except Exception:
        return False


def download_with_curl(url: str, dest: Path) -> None:
    cmd = [
        "curl.exe",
        "-L",
        "-C",
        "-",
        "--retry",
        "5",
        "--retry-delay",
        "3",
        "--output",
        str(dest),
        url,
    ]
    run_command(cmd)


def download_model() -> Path:
    sys.path.insert(0, str(PROJECT_ROOT))
    from core.model_manager import (
        BIRD_DETECTOR_MODEL_URL,
        get_bird_detector_model_path,
    )

    model_path = Path(get_bird_detector_model_path())
    model_path.parent.mkdir(parents=True, exist_ok=True)
    if is_model_usable(model_path):
        print(f"[OK] Reusing existing model: {model_path}")
        return model_path

    sources = [
        BIRD_DETECTOR_MODEL_URL,
        "https://mirror.twds.com.tw/kde-application/digikam/autotags/yolo11n.onnx",
    ]
    errors: list[str] = []
    for source in sources:
        print(f"[INFO] Downloading model from: {source}")
        try:
            download_with_curl(source, model_path)
            if is_model_usable(model_path):
                return model_path
            errors.append(f"{source} (downloaded but validation failed)")
        except Exception as exc:
            errors.append(f"{source} ({exc})")

    raise RuntimeError("All model download sources failed: " + "; ".join(errors))


def verify_install(model_path: Path) -> None:
    sys.path.insert(0, str(PROJECT_ROOT))
    from core.bird_detector import BirdDetector

    detector = BirdDetector(str(model_path))
    input_name = detector.input_name
    in_w = detector.input_width
    in_h = detector.input_height
    print(f"[OK] Detector loaded: input={input_name}, size={in_w}x{in_h}")


def main() -> int:
    os.chdir(PROJECT_ROOT)
    print("Installing Bird ROI module...")
    try:
        install_packages()
        model_path = download_model()
        verify_install(model_path)
        size_mb = model_path.stat().st_size / 1024 / 1024
        print(f"[OK] Bird ROI install completed: {model_path} ({size_mb:.1f} MB)")
        return 0
    except Exception as exc:
        print(f"[FAIL] Bird ROI install failed: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
