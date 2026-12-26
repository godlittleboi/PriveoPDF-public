"""Keep worker threads and Qt from destroying or blocking each other."""

from __future__ import annotations

import gc
from collections.abc import Callable

from PySide6.QtCore import QObject, QThread, QTimer

# Upper bound per runner when the window closes; a cancelled worker stops far sooner.
SHUTDOWN_WAIT_MS = 5000
GARBAGE_CHECK_MS = 1000


def shutdown_runner_thread(
    thread: QThread | None,
    cancel: Callable[[], object] | None = None,
    timeout_ms: int = SHUTDOWN_WAIT_MS,
) -> bool:
    """Cancel, quit and wait (B22: closing during a job aborted Python).

    `quit()` is called directly: the worker's queued `finished -> quit` cannot be
    delivered while the GUI thread is blocked in `wait()`. Returns False if the
    thread is still running after `timeout_ms`.
    """

    if thread is None:
        return True
    if cancel is not None:
        cancel()
    thread.quit()
    return thread.wait(timeout_ms)


def start_worker_thread(worker: QObject, done: Callable[[], object]) -> QThread:
    """Run `worker.run` in a new thread; `done` releases both in the GUI thread.

    `done` must be a slot of a GUI-thread QObject, so the queued `finished`
    reaches it after the thread loop ended; it waits for the thread, then drops
    its references. No Python QObject is destroyed in the worker thread: there
    PySide takes the GIL under a Qt signal lock that the GUI thread, holding the
    GIL, may be waiting for (#501).
    """

    thread = QThread()
    worker.moveToThread(thread)
    thread.started.connect(worker.run)  # type: ignore[attr-defined]
    worker.finished.connect(thread.quit)  # type: ignore[attr-defined]
    thread.finished.connect(done)
    thread.start()
    return thread


def collect_due_garbage() -> None:
    """Collect the oldest generation that Python would have collected by itself."""

    due = [count > limit for count, limit in zip(gc.get_count(), gc.get_threshold(), strict=True)]
    if any(due):
        gc.collect(max(generation for generation, late in enumerate(due) if late))


def collect_garbage_in_gui_thread(application: QObject) -> QTimer:
    """Stop Python from collecting its reference cycles in whatever thread allocates.

    In a worker thread, a collected slot makes PySide disconnect its Qt signal: it
    takes the GIL under the Qt signal lock that the GUI thread, holding the GIL, may
    be waiting for. The window then froze for good (#501).
    """

    gc.disable()
    timer = QTimer(application)
    timer.timeout.connect(collect_due_garbage)
    timer.start(GARBAGE_CHECK_MS)
    return timer
