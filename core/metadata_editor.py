"""Metadata editor for batch EXIF operations."""

from pathlib import Path
from typing import List


class MetadataEditor:
    """Edit EXIF metadata for images."""

    def __init__(self):
        self.pyexiv2_available = self._check_pyexiv2()

    def _check_pyexiv2(self) -> bool:
        """Check if pyexiv2 is available."""
        try:
            import pyexiv2
            return True
        except ImportError:
            return False

    def batch_update_keywords(self, paths: List[str], keywords: List[str]) -> dict:
        """Add keywords to multiple images."""
        if not self.pyexiv2_available:
            return {"success": 0, "failed": 0, "error": "pyexiv2 not installed"}

        import pyexiv2

        success = 0
        failed = 0

        for path in paths:
            try:
                img = pyexiv2.Image(path)
                existing = img.read_iptc().get("Iptc.Application2.Keywords", [])
                if isinstance(existing, str):
                    existing = [existing]

                new_keywords = list(set(existing + keywords))
                img.modify_iptc({"Iptc.Application2.Keywords": new_keywords})
                img.close()
                success += 1
            except Exception:
                failed += 1

        return {"success": success, "failed": failed}

    def copy_metadata(self, source: str, targets: List[str]) -> dict:
        """Copy metadata from source to target images."""
        if not self.pyexiv2_available:
            return {"success": 0, "failed": 0, "error": "pyexiv2 not installed"}

        import pyexiv2

        try:
            src_img = pyexiv2.Image(source)
            src_exif = src_img.read_exif()
            src_iptc = src_img.read_iptc()
            src_img.close()
        except Exception:
            return {"success": 0, "failed": len(targets), "error": "Failed to read source"}

        success = 0
        failed = 0

        for target in targets:
            try:
                tgt_img = pyexiv2.Image(target)
                tgt_img.modify_exif(src_exif)
                tgt_img.modify_iptc(src_iptc)
                tgt_img.close()
                success += 1
            except Exception:
                failed += 1

        return {"success": success, "failed": failed}

    def strip_gps(self, paths: List[str]) -> dict:
        """Remove GPS data from images."""
        if not self.pyexiv2_available:
            return {"success": 0, "failed": 0, "error": "pyexiv2 not installed"}

        import pyexiv2

        success = 0
        failed = 0

        gps_tags = [
            "Exif.GPSInfo.GPSLatitude",
            "Exif.GPSInfo.GPSLongitude",
            "Exif.GPSInfo.GPSAltitude",
            "Exif.GPSInfo.GPSLatitudeRef",
            "Exif.GPSInfo.GPSLongitudeRef",
        ]

        for path in paths:
            try:
                img = pyexiv2.Image(path)
                for tag in gps_tags:
                    try:
                        img.clear_exif_tag(tag)
                    except:
                        pass
                img.close()
                success += 1
            except Exception:
                failed += 1

        return {"success": success, "failed": failed}

    def update_copyright(self, paths: List[str], copyright_text: str, author: str = "") -> dict:
        """Update copyright and author information."""
        if not self.pyexiv2_available:
            return {"success": 0, "failed": 0, "error": "pyexiv2 not installed"}

        import pyexiv2

        success = 0
        failed = 0

        for path in paths:
            try:
                img = pyexiv2.Image(path)
                updates = {"Exif.Image.Copyright": copyright_text}
                if author:
                    updates["Exif.Image.Artist"] = author
                    updates["Iptc.Application2.Byline"] = author

                img.modify_exif(updates)
                img.close()
                success += 1
            except Exception:
                failed += 1

        return {"success": success, "failed": failed}
