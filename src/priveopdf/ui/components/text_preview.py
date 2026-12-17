"""Check a private preview using the same isolated editor and reader as the export."""

from __future__ import annotations

import tempfile
from collections import Counter
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QImage

from priveopdf.domain.edits import TextChange, line_positions
from priveopdf.domain.jobs import JobRequest, JobResult, OperationType
from priveopdf.workers.job_runner import QtJobRunner
from priveopdf.workers.render_client import RemotePdfDocument


class TextPreview(QObject):
    finished = Signal(str)

    def __init__(self, parent: QObject, original: RemotePdfDocument) -> None:
        super().__init__(parent)
        self._original = original
        self.document = RemotePdfDocument(self)
        self.document.loaded.connect(self._loaded)
        self._original.resultReady.connect(self._received)
        self.document.resultReady.connect(self._received)
        self._runner = runner = QtJobRunner(self)
        self.destroyed.connect(lambda: runner.shutdown())
        self._runner.finished.connect(self._written)
        self._temp: tempfile.TemporaryDirectory[str] | None = None
        self._pending: set[tuple[bool, int]] = set()
        self._images: dict[bool, QImage] = {}
        self._texts: dict[bool, str] = {}
        self._outside: dict[bool, Counter] = {}
        self.change: TextChange | None = None
        self.ready = False
        self._remaining: list[int] = []

    def busy(self) -> bool:
        return self._runner.is_running() or (self.change is not None and not self.ready)

    def clear(self) -> None:
        self.ready = False
        self.change = None
        for is_copy, request in self._pending:
            if not is_copy:
                self._original.cancel_request(request)
        self._pending.clear()
        self._remaining.clear()
        self._images.clear()
        self._texts.clear()
        self._outside.clear()
        self.document.close()
        if self._runner.is_running():
            self._runner.cancel()
        elif self._temp is not None:
            self._temp.cleanup()
            self._temp = None

    def start(self, source: Path, identity: tuple[int, ...], change: TextChange) -> None:
        if self.busy():
            return
        self.clear()
        self._temp = tempfile.TemporaryDirectory(prefix="priveopdf-text-")
        folder = Path(self._temp.name)
        self.change = change
        self._runner.start(
            JobRequest(
                OperationType.EDIT_PDF,
                (source,),
                folder,
                {
                    "source_identity": identity,
                    "text_change": change,
                    "output_path": folder / "preview.pdf",
                },
            )
        )

    def _written(self, result: JobResult) -> None:
        if self.change is None or not result.success:
            self._fail(result.technical_detail or "user_cancelled")
            return
        self.document.load(str(result.output_files[0]))

    def _loaded(self, error: object) -> None:
        if self.change is None:
            return
        if (
            error != self.document.Error.None_
            or self.document.pageCount() != self._original.pageCount()
        ):
            self._fail()
            return
        self._remaining = list(dict.fromkeys(entry.page for entry in self.change.corrections))
        self._next()

    def _next(self) -> None:
        index = self._remaining[-1]
        if self.document.pagePointSize(index) != self._original.pagePointSize(index):
            self._fail()
            return
        size = self.document.pagePointSize(index)
        scale = 1440 / max(size.width(), size.height())
        pixels = [max(1, round(v * scale)) for v in (size.width(), size.height())]
        for is_copy, doc in ((False, self._original), (True, self.document)):
            self._pending.add((is_copy, doc.request("page_text", page=index, check_margins=True)))
            render = doc.request("render", page=index, size=pixels, annotations=True)
            self._pending.add((is_copy, render))

    def _received(self, request: int, action: str, result: object) -> None:
        is_copy = self.sender() is self.document
        if (is_copy, request) not in self._pending or self.change is None:
            return
        self._pending.remove((is_copy, request))
        if (
            action == "page_text"
            and isinstance(result, dict)
            and isinstance(result.get("text"), str)
        ):
            if not isinstance(result.get("bounds"), list):
                self._fail()
                return
            self._outside[is_copy] = Counter(tuple(box) for box in result["bounds"])
            self._texts[is_copy] = result["text"]
        elif action == "render" and isinstance(result, QImage) and not result.isNull():
            self._images[is_copy] = result
        else:
            self._fail()
            return
        if self._pending:
            return
        # Compare each page against simultaneous edits to the original. One
        # correction must never match text added by an earlier correction.
        page = self._remaining.pop()
        original = self._texts[False].replace("\r\n", "\n").replace("\r", "\n")
        actual = self._texts[True].replace("\r\n", "\n").replace("\r", "\n")
        edits = []
        for change in self.change.corrections:
            if change.page != page:
                continue
            old = change.original
            if change.target:
                occurrence, count = change.target
                matches = line_positions(original, old)
                if len(matches) != count:
                    self._fail("text_ambiguous")
                    return
                first = matches[occurrence - 1]
            else:
                first = original.find(old)
            if first < 0:
                self._fail()
                return
            if not change.target and original.find(old, first + 1) >= 0:
                self._fail("text_ambiguous")
                return
            edits.append((first, first + len(old), change.replacement))
        end = len(original)
        expected = original
        for start, stop, replacement in sorted(edits, reverse=True):
            if stop > end:
                self._fail("text_ambiguous")
                return
            if not replacement:
                # A removed line has no bounding box and contributes no
                # separator. Work backwards so adjacent deletions compose.
                if (start and original[start - 1] != "\n") or (
                    stop < len(original) and original[stop] != "\n"
                ):
                    self._fail()
                    return
                if expected[stop : stop + 1] == "\n":
                    stop += 1
                elif start:
                    start -= 1
            expected = expected[:start] + replacement + expected[stop:]
            end = start
        # Extraction alone also finds words that run off the printed page.
        if self._outside[True] - self._outside[False]:
            self._fail("text_overflow")
            return
        if actual != expected or self._images[True] == self._images[False]:
            self._fail()
            return
        self._images.clear()
        self._texts.clear()
        if self._remaining:
            self._next()
        else:
            self.ready = True
            self.finished.emit("")

    def _fail(self, code: str = "text_unverified") -> None:
        self.clear()
        self.finished.emit(code)
