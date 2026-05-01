"""Lazy ``azlmbr`` import shim.

Importing ``azlmbr`` at module load time would crash anything that
isn't running inside the Editor (notably: pytest on a developer
laptop). All entity / component / prefab tools go through this shim:

    from . import _azlmbr_shim
    az = _azlmbr_shim.get()
    eid = az.entity.EntityId(...)

Tests substitute a fake module via :func:`set_for_tests` so the tool
logic can be exercised without Editor.

This shim does NOT abstract the azlmbr API. Tools still call
``az.<subsystem>.<class>.<method>`` directly — the shim is only here
to let pytest run.
"""
from __future__ import annotations

from typing import Any, Optional


_azlmbr: Optional[Any] = None


def get() -> Any:
    """Return the loaded ``azlmbr`` (or test stub). Imports lazily.

    Raises ``RuntimeError`` if neither real nor test-substituted azlmbr
    is available — that means a tool was called outside the Editor and
    no test stub set up. Caller-side error message includes the hint.
    """
    global _azlmbr
    if _azlmbr is not None:
        return _azlmbr
    try:
        import azlmbr  # type: ignore   # noqa: PLC0415
        _azlmbr = azlmbr
        return _azlmbr
    except ImportError as exc:
        raise RuntimeError(
            "azlmbr not available — this tool needs the O3DE Editor's embedded "
            "Python interpreter. Either run inside Editor, or call "
            "_azlmbr_shim.set_for_tests(<stub>) from a test harness."
        ) from exc


def set_for_tests(stub: Any) -> None:
    """Test helper. Production code never calls this."""
    global _azlmbr
    _azlmbr = stub


def reset_for_tests() -> None:
    """Test helper — undo :func:`set_for_tests`."""
    global _azlmbr
    _azlmbr = None
