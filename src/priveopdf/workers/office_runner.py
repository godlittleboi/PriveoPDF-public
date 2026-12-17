"""Keep staging, conversion, cancellation and validation off the Qt UI thread."""

from PySide6.QtCore import QThread

from priveopdf.domain.jobs import JobResult
from priveopdf.workers.office_conversion import (
    OfficeConversion,
    OfficeError,
    OfficeRequest,
    SheetInventory,
)
from priveopdf.workers.thread_shutdown import shutdown_runner_thread


class OfficeRunner(QThread):
    _conversion: OfficeConversion | None = None
    _request: OfficeRequest | None = None
    result: JobResult | SheetInventory | None = None

    def submit(self, request: OfficeRequest) -> None:
        if self.is_running():
            raise RuntimeError("office job already in progress")
        self.result = None
        self._conversion = OfficeConversion()
        self._request = request
        self.start()

    def is_running(self) -> bool:
        return self._request is not None

    def cancel(self) -> None:
        if self._conversion is not None:
            self._conversion.cancel()

    def shutdown(self) -> bool:
        return shutdown_runner_thread(self, self.cancel)

    def run(self) -> None:
        if self._request is None or self._conversion is None:
            return
        try:
            self.result = self._conversion.run(self._request)
            return
        except OfficeError as exc:
            code = str(exc)
        except Exception:  # Never report a path or document content in diagnostics.
            code = "failed"
        self.result = JobResult(False, (), (), "Import impossible.", technical_detail=code)

    def take_result(self) -> JobResult | SheetInventory | None:
        result = self.result
        self.result = None
        self._conversion = None
        self._request = None
        return result
