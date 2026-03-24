"""EXIF timestamp extraction with broad RAW format support via pyexiv2."""

import os
from datetime import datetime

import pyexiv2


def _file_mtime(image_path: str) -> datetime:
    """Return file modification time as a datetime."""
    return datetime.fromtimestamp(os.path.getmtime(image_path))


def _read_exif(image_path: str) -> dict:
    """Read EXIF data using pyexiv2, handling unicode paths via bytes."""
    try:
        with open(image_path, "rb") as f:
            data = f.read()
        img = pyexiv2.ImageData(data)
        exif = img.read_exif()
        img.close()
        return exif
    except Exception:
        return {}


def extract_timestamp(image_path: str) -> datetime:
    """Extract the best available timestamp from an image.

    Fallback chain:
        1. DateTimeOriginal + SubSecTimeOriginal (microsecond precision)
        2. DateTimeOriginal alone
        3. File modification time
    """
    exif = _read_exif(image_path)

    dt_str = exif.get("Exif.Photo.DateTimeOriginal") or exif.get("Exif.Image.DateTime")
    if not dt_str:
        return _file_mtime(image_path)

    try:
        dt = datetime.strptime(dt_str, "%Y:%m:%d %H:%M:%S")
    except ValueError:
        return _file_mtime(image_path)

    subsec = exif.get("Exif.Photo.SubSecTimeOriginal")
    if subsec is not None:
        try:
            fraction = float(f"0.{str(subsec).strip()}")
            dt = dt.replace(microsecond=int(fraction * 1_000_000))
        except ValueError:
            pass

    return dt


def extract_exif_display(image_path: str) -> dict:
    """Extract common EXIF fields for display. Returns {cn_name: value_str}."""
    exif = _read_exif(image_path)
    if not exif:
        return {}

    tag_map = {
        "Exif.Image.Make": "相机",
        "Exif.Image.Model": "型号",
        "Exif.Photo.LensModel": "镜头",
        "Exif.Photo.ISOSpeedRatings": "ISO",
        "Exif.Photo.ExposureTime": "快门",
        "Exif.Photo.FNumber": "光圈",
        "Exif.Photo.FocalLength": "焦距",
        "Exif.Photo.DateTimeOriginal": "拍摄时间",
        "Exif.Photo.ExposureBiasValue": "曝光补偿",
        "Exif.Photo.WhiteBalance": "白平衡",
        "Exif.Photo.PixelXDimension": "宽度",
        "Exif.Photo.PixelYDimension": "高度",
    }

    result = {}
    for tag_key, cn_name in tag_map.items():
        val = exif.get(tag_key)
        if val is None:
            continue
        val = str(val)
        if tag_key == "Exif.Photo.FNumber" and "/" in val:
            try:
                num, den = val.split("/")
                val = f"f/{int(num) / int(den):.1f}"
            except ValueError:
                val = f"f/{val}"
        elif tag_key == "Exif.Photo.FocalLength" and "/" in val:
            try:
                num, den = val.split("/")
                val = f"{int(num) / int(den):.0f}mm"
            except ValueError:
                val = f"{val}mm"
        result[cn_name] = val

    return result
