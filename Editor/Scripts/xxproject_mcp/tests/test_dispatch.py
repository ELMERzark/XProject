"""Tests for MainThreadDispatcher (queue + drain)."""
from __future__ import annotations

import threading
import time

import pytest

from xxproject_mcp.dispatch import MainThreadDispatcher


def test_drain_runs_function_and_stores_result():
    d = MainThreadDispatcher()

    submitter_thread_result = {}

    def submitter():
        pending = d.submit(lambda: 7 * 6, timeout_sec=2.0)
        submitter_thread_result["pending"] = pending

    t = threading.Thread(target=submitter)
    t.start()
    # Wait for submit to enqueue.
    time.sleep(0.05)
    assert d.pending_count() == 1

    # We are the "main thread" — drain.
    ran = d.drain_once()
    assert ran == 1

    t.join(timeout=2)
    pending = submitter_thread_result["pending"]
    assert pending.error is None
    assert pending.result == 42


def test_function_exception_recorded_as_error_not_propagated():
    d = MainThreadDispatcher()
    holder = {}

    def submitter():
        holder["pending"] = d.submit(_boom, timeout_sec=2.0)

    t = threading.Thread(target=submitter); t.start()
    time.sleep(0.05)
    d.drain_once()
    t.join(timeout=2)

    pending = holder["pending"]
    assert pending.result is None
    assert "boom" in pending.error
    assert pending.error_traceback is not None
    assert "RuntimeError" in pending.error_traceback


def _boom():
    raise RuntimeError("boom from main-thread call")


def test_timeout_returns_pending_with_error_even_if_never_drained():
    d = MainThreadDispatcher()
    pending = d.submit(lambda: "should never run", timeout_sec=0.1)
    assert pending.error is not None
    assert "timed out" in pending.error.lower()


def test_drain_respects_max_calls_per_drain():
    d = MainThreadDispatcher()

    counter = {"n": 0}
    def make_inc():
        def inc():
            counter["n"] += 1
            return counter["n"]
        return inc

    threads = []
    for _ in range(5):
        t = threading.Thread(target=lambda: d.submit(make_inc(), timeout_sec=2.0))
        t.start()
        threads.append(t)
    time.sleep(0.05)

    # Process only 2 in this drain; 3 left for next drain.
    ran = d.drain_once(max_calls_per_drain=2)
    assert ran == 2
    assert d.pending_count() == 3
    # Drain rest.
    assert d.drain_once(max_calls_per_drain=10) == 3
    assert d.pending_count() == 0

    for t in threads:
        t.join(timeout=2)


def test_drain_returns_zero_when_queue_empty():
    d = MainThreadDispatcher()
    assert d.drain_once() == 0


def test_concurrent_submitters_all_get_their_own_result():
    """N threads each submit a unique computation; each gets its own
    result back without cross-contamination."""
    d = MainThreadDispatcher()
    N = 16
    barrier = threading.Barrier(N)
    results: list = [None] * N

    def submitter(i: int):
        barrier.wait()
        results[i] = d.submit(lambda i=i: i * 100, timeout_sec=3.0)

    ts = [threading.Thread(target=submitter, args=(i,)) for i in range(N)]
    for t in ts: t.start()

    # Slow draining so submitters interleave.
    deadline = time.monotonic() + 3.0
    while time.monotonic() < deadline:
        d.drain_once(max_calls_per_drain=4)
        if all(r is not None for r in results):
            break
        time.sleep(0.01)

    for t in ts: t.join(timeout=3)
    for i, r in enumerate(results):
        assert r is not None and r.error is None
        assert r.result == i * 100
