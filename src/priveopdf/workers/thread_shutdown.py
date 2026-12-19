"""Stop a runner's QThread before Qt can destroy it while it still runs."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QObject, QThread

# Upper bound per runner when the window closes; a cancelled worker stops far sooner.
SHUTDOWN_WAIT_MS = 5000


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
