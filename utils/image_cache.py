from collections import OrderedDict
from PySide6.QtGui import QPixmap


class ImageCache:
    """LRU cache mapping (path, size_tuple) -> QPixmap with a byte-size cap."""

    def __init__(self, max_bytes: int = 200 * 1024 * 1024):
        self._max_bytes = max_bytes
        self._cache: OrderedDict[tuple[str, tuple[int, int]], QPixmap] = OrderedDict()
        self._current_bytes = 0

    def get(self, path: str, size: tuple[int, int]) -> QPixmap | None:
        """Return cached pixmap or None. Moves entry to end on access."""
        key = (path, size)
        if key not in self._cache:
            return None
        self._cache.move_to_end(key)
        return self._cache[key]

    def put(self, path: str, size: tuple[int, int], pixmap: QPixmap) -> None:
        """Add pixmap to cache, evicting oldest entries if over cap."""
        key = (path, size)
        entry_size = self._estimate_size(pixmap)

        # If already cached, remove old entry first
        if key in self._cache:
            old = self._cache.pop(key)
            self._current_bytes -= self._estimate_size(old)

        # Evict oldest entries until there is room
        while self._current_bytes + entry_size > self._max_bytes and self._cache:
            _, evicted = self._cache.popitem(last=False)
            self._current_bytes -= self._estimate_size(evicted)

        self._cache[key] = pixmap
        self._current_bytes += entry_size

    def _estimate_size(self, pixmap: QPixmap) -> int:
        """Estimate pixmap memory usage: width * height * 4 bytes (RGBA)."""
        return pixmap.width() * pixmap.height() * 4

    def clear(self) -> None:
        """Empty the cache."""
        self._cache.clear()
        self._current_bytes = 0
