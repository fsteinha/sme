"""Editor core implementing a chunked buffer and basic operations.

This is a minimal prototype aligned with the Realisierungskonzept:
- chunked file loading (configurable chunk size)
- safe save (write-to-temp + atomic replace)
- simple undo/redo via command stack
"""
from __future__ import annotations

import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List, Optional, Tuple


class Editor:
    def __init__(self, chunk_size: int = 128 * 1024):
        self.chunk_size = chunk_size
        self.filepath: Optional[str] = None
        self.filesize: int = 0
        self._chunk_cache: Dict[int, str] = {}
        self._cache_order: List[int] = []
        self._max_cached = 4
        self.executor = ThreadPoolExecutor(max_workers=2)

        # Simple undo/redo stacks: store tuples ('insert'|'delete', pos, text)
        self._undo: List[Tuple[str, int, str]] = []
        self._redo: List[Tuple[str, int, str]] = []

    # --- File / chunk management ---
    def load(self, path: str) -> None:
        path = os.fspath(path)
        self.filepath = path
        self.filesize = os.path.getsize(path)
        # Load first chunk
        self._load_chunk(0)

    def _chunk_count(self) -> int:
        return (self.filesize + self.chunk_size - 1) // self.chunk_size

    def _load_chunk(self, index: int) -> str:
        if index in self._chunk_cache:
            return self._chunk_cache[index]

        assert self.filepath is not None
        start = index * self.chunk_size
        with open(self.filepath, "r", encoding="utf-8", errors="replace") as f:
            f.seek(start)
            data = f.read(self.chunk_size)

        # cache management (LRU-ish)
        self._chunk_cache[index] = data
        self._cache_order.append(index)
        while len(self._cache_order) > self._max_cached:
            old = self._cache_order.pop(0)
            self._chunk_cache.pop(old, None)

        return data

    def read_range(self, start: int, end: int) -> str:
        if start >= end:
            return ""
        if self.filepath is None:
            return ""

        # read across chunks
        out = []
        s = start
        while s < end:
            idx = s // self.chunk_size
            chunk = self._load_chunk(idx)
            within = s - idx * self.chunk_size
            take = min(end - s, len(chunk) - within)
            out.append(chunk[within : within + take])
            s += take
            if take == 0:
                break

        return "".join(out)

    # --- Editing operations ---
    def insert(self, pos: int, text: str) -> None:
        # naive approach: read tail and write whole file for now
        if self.filepath is None:
            # working on in-memory buffer not backed by file
            raise RuntimeError("No file loaded")

        tail = self.read_range(pos, self.filesize)
        head = self.read_range(0, pos)
        new_content = head + text + tail
        self._write_atomic(new_content)
        self.filesize = len(new_content.encode("utf-8"))
        self._undo.append(("insert", pos, text))
        self._redo.clear()

    def delete(self, start: int, end: int) -> None:
        if self.filepath is None:
            raise RuntimeError("No file loaded")

        head = self.read_range(0, start)
        tail = self.read_range(end, self.filesize)
        deleted = self.read_range(start, end)
        new_content = head + tail
        self._write_atomic(new_content)
        self.filesize = len(new_content.encode("utf-8"))
        self._undo.append(("delete", start, deleted))
        self._redo.clear()

    # --- Undo / Redo ---
    def undo(self) -> bool:
        if not self._undo:
            return False
        op, pos, text = self._undo.pop()
        if op == "insert":
            # remove inserted text
            self.delete(pos, pos + len(text))
            # record redo without duplicating history (delete pushed undo)
            self._redo.append(("insert", pos, text))
        elif op == "delete":
            self.insert(pos, text)
            self._redo.append(("delete", pos, text))
        return True

    def redo(self) -> bool:
        if not self._redo:
            return False
        op, pos, text = self._redo.pop()
        if op == "insert":
            self.insert(pos, text)
            self._undo.append(("insert", pos, text))
        elif op == "delete":
            self.delete(pos, pos + len(text))
            self._undo.append(("delete", pos, text))
        return True

    # --- Saving ---
    def _write_atomic(self, content: str) -> None:
        assert self.filepath is not None
        dirpath = os.path.dirname(self.filepath) or "."
        fd, tmp = tempfile.mkstemp(dir=dirpath)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(content)
            os.replace(tmp, self.filepath)
        finally:
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except Exception:
                    pass

    def save_async(self, content: str) -> None:
        if self.filepath is None:
            raise RuntimeError("No file loaded")
        self.executor.submit(self._write_atomic, content)

    def __repr__(self) -> str:
        return f"<Editor file={self.filepath!r} size={self.filesize}>"
