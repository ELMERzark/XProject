"""Main-thread dispatcher.

O3DE's ``azlmbr.*`` APIs (entity, component, prefab, transform) are
NOT thread-safe. Any call from a non-main thread risks a hard crash
or corrupted scene state. So:

  - :class:`MainThreadDispatcher` keeps a queue of pending calls
  - The HTTP listener thread submits a call + a ``threading.Event``
  - The Editor's tick handler (or a ``QTimer``) drains the queue from
    the main thread, runs each call, stuffs result/error back, signals
    the Event
  - The listener thread blocks on the Event (with timeout) and then
    serializes the result back over HTTP

Pure-Python tools (``ping``, ``list_tools``) bypass this — they're
flagged ``requires_main_thread=False`` in the registry and run on the
listener thread directly.

This module is **Editor-agnostic**: tests substitute a fake "tick"
loop (just call :meth:`drain_once` from the test thread) so the queue
contract is exercised without the Editor.
"""
from __future__ import annotations

import threading
import time
import traceback
from dataclasses import dataclass, field
from queue import Queue, Empty
from typing import Any, Callable, Optional


@dataclass
class _PendingCall:
    fn: Callable[[], Any]
    done: threading.Event = field(default_factory=threading.Event)
    result: Any = None
    error: Optional[str] = None
    error_traceback: Optional[str] = None


class MainThreadDispatcher:
    """Queue-based marshaller: submit from any thread, run on the thread
    that calls :meth:`drain_once` (which IS the main thread in production).
    """

    def __init__(self, *, max_queue_depth: int = 256) -> None:
        # ``maxsize`` is a soft DoS guard — if a runaway client floods
        # us, ``submit`` blocks rather than blowing memory. 256 fits
        # comfortably in the human-tolerable latency band even at 60 fps.
        self._q: Queue[_PendingCall] = Queue(maxsize=max_queue_depth)

    def submit(
        self,
        fn: Callable[[], Any],
        *,
        timeout_sec: float = 10.0,
    ) -> _PendingCall:
        """Enqueue ``fn`` and block until the main thread runs it.

        Returns the completed :class:`_PendingCall` so callers can read
        ``.result`` / ``.error``. ``timeout_sec`` covers BOTH queueing
        (waiting for room in the bounded queue) AND execution (waiting
        for the main thread to drain). On timeout, returns the call
        with ``error`` set; the call may still execute later — that's
        accepted because Editor scene mutations are idempotent at our
        granularity (entity_create returns a fresh id each time, so a
        late-completing duplicate is cosmetic, not corrupting).
        """
        pending = _PendingCall(fn=fn)
        deadline = time.monotonic() + timeout_sec

        try:
            # ``put`` with timeout so a saturated queue doesn't deadlock
            # the listener — it gets a clean error to send back.
            self._q.put(pending, timeout=max(0.01, deadline - time.monotonic()))
        except Exception as exc:   # noqa: BLE001 (queue.Full + edge cases)
            pending.error = f"submit failed (queue saturated?): {exc}"
            pending.done.set()
            return pending

        remaining = max(0.0, deadline - time.monotonic())
        if not pending.done.wait(timeout=remaining):
            pending.error = f"main-thread dispatch timed out after {timeout_sec}s"
            pending.done.set()
        return pending

    def drain_once(self, *, max_calls_per_drain: int = 16) -> int:
        """Run up to ``max_calls_per_drain`` queued calls. Returns the
        number actually run. Call this from the Editor tick handler.

        ``max_calls_per_drain`` keeps a single Editor frame from being
        starved by a giant ``batch_run`` — the rest gets picked up next
        tick. With 60fps that's ~1000 ops/sec which is plenty for map
        construction and well under the threshold where the user notices
        Editor stutter.
        """
        ran = 0
        while ran < max_calls_per_drain:
            try:
                pending = self._q.get_nowait()
            except Empty:
                break
            try:
                pending.result = pending.fn()
            except BaseException as exc:   # noqa: BLE001 — must NEVER let exception escape into Editor tick
                pending.error = f"{type(exc).__name__}: {exc}"
                pending.error_traceback = traceback.format_exc()
            finally:
                pending.done.set()
            ran += 1
        return ran

    def pending_count(self) -> int:
        """For diagnostics / health endpoints."""
        return self._q.qsize()


# Process-global singleton. ``server.py`` reads this. The Editor tick
# handler in ``bootstrap.py`` calls ``GLOBAL_DISPATCHER.drain_once()``.
# Tests build their own dispatcher and patch this attribute.
GLOBAL_DISPATCHER = MainThreadDispatcher()
