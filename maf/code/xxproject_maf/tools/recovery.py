"""Stuck-task recovery — shared between the ``maf clean stuck`` CLI
(``cli/commands/state_cmds.py``) and ``MainLoop`` startup auto-run
(``supervisors/main_loop.py``).

Single responsibility: scan ``IN_PROGRESS`` / ``FAILING`` tasks, look
up the most recent matching ``{task_id}.attempt{N}.result.json`` in
``maf/mcp_queue/``, and if it says ``ok=true`` mark the task VERIFIED
+ cascade the feature state. The pain this addresses is documented
in V9.3 and re-cited by V9.6: TaskStop / process death between
"git auto-commit of pump result" and "TaskController marks task
verified" stranded tasks IN_PROGRESS even though disk state was
correct.

V9.3 implemented this as a CLI handler. V9.6 promotes it to a shared
helper so MainLoop can also auto-run it on entry — a stranded task
self-heals on the next ``maf run`` instead of needing manual CLI
intervention.

V9.10 C also adds :func:`clean_queue` for sweeping old spec / result
JSON files off disk (the .gitignore now hides them but they still
accumulate locally — 44 files after V9.7-V9.9 alone).
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Optional

from .. import paths as _paths
from ..memory import FeatureState, ProjectStateStore, TaskState


_STUCK_STATES = (TaskState.IN_PROGRESS, TaskState.FAILING)


def _find_latest_result_for_task(task_id: str, queue_dir: Path) -> Optional[Path]:
    """Return the latest ``{task_id}.attempt{N}.result.json`` in
    ``queue_dir`` (highest N), or ``None`` if none exists."""
    pattern = re.compile(rf"^{re.escape(task_id)}\.attempt(\d+)\.result\.json$")
    best_n = -1
    best_path: Optional[Path] = None
    if not queue_dir.exists():
        return None
    for p in queue_dir.iterdir():
        m = pattern.match(p.name)
        if m:
            n = int(m.group(1))
            if n > best_n:
                best_n = n
                best_path = p
    return best_path


def _result_says_ok(result_path: Path) -> bool:
    """``True`` iff the file parses as JSON dict with ``ok: true``."""
    try:
        data = json.loads(result_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if not isinstance(data, dict):
        return False
    return bool(data.get("ok"))


def clean_stuck(
    *,
    store: Optional[ProjectStateStore] = None,
    queue_dir: Optional[Path] = None,
    target_task_id: Optional[str] = None,
    dry_run: bool = False,
) -> dict:
    """Run the stuck-task recovery scan + (optionally) the mutation.

    Args:
      store: ProjectStateStore (defaults to the canonical one).
      queue_dir: mcp_queue path (defaults to ``MAF_ROOT/mcp_queue``).
      target_task_id: restrict to one task. ``None`` = all stuck tasks.
      dry_run: when True, do not mutate; the returned ``cleaned`` list
        is empty and ``would_clean`` lists what mark would happen.

    Returns:
      ``{
        "candidates_seen": int,         # total tasks in IN_PROGRESS/FAILING
        "would_clean": [task_id, ...],  # tasks the scan thinks should verify
        "skipped": [{task_id, reason}], # tasks scanned but not verified
        "cleaned": [task_id, ...],      # actually verified (empty in dry_run)
        "features_cascaded": [feat_id, ...],
      }``

    ``target_task_id=<unknown>`` returns all-empty (no error). Caller
    surfaces "task not found" if it cares.
    """
    if store is None:
        store = ProjectStateStore(_paths.MEMORY_FILE)
    if queue_dir is None:
        queue_dir = _paths.MAF_ROOT / "mcp_queue"

    state = store.load()
    candidates = [t for t in state.tasks if t.state in _STUCK_STATES]
    if target_task_id is not None:
        candidates = [t for t in candidates if t.id == target_task_id]

    plan: list[tuple] = []    # (task, action: "verify"|"skip", reason)
    for t in candidates:
        result_path = _find_latest_result_for_task(t.id, queue_dir)
        if result_path is None:
            plan.append((t, "skip", "no result file in mcp_queue"))
            continue
        if not _result_says_ok(result_path):
            plan.append((t, "skip", f"result {result_path.name} says ok=false"))
            continue
        plan.append((t, "verify", f"result {result_path.name} ok=true"))

    would_clean = [t.id for (t, a, _) in plan if a == "verify"]
    skipped = [{"task_id": t.id, "reason": r} for (t, a, r) in plan if a == "skip"]

    cleaned_ids: list[str] = []
    cascaded_feature_ids: list[str] = []
    if not dry_run and would_clean:
        with store.transaction() as st:
            target_ids = set(would_clean)
            for live_t in st.tasks:
                if live_t.id in target_ids:
                    live_t.state = TaskState.VERIFIED
                    cleaned_ids.append(live_t.id)
            # Cascade: any feature whose tasks are ALL verified → feature VERIFIED
            for feat in st.features:
                if feat.state is FeatureState.VERIFIED:
                    continue
                feat_task_ids = set(feat.task_ids)
                feat_tasks = [t for t in st.tasks if t.id in feat_task_ids]
                if feat_tasks and all(t.state is TaskState.VERIFIED for t in feat_tasks):
                    feat.state = FeatureState.VERIFIED
                    cascaded_feature_ids.append(feat.id)

    return {
        "candidates_seen": len(candidates),
        "would_clean": would_clean,
        "skipped": skipped,
        "cleaned": cleaned_ids,
        "features_cascaded": cascaded_feature_ids,
    }


# --- V9.10 C: queue file cleanup ---


_QUEUE_FILE_RE = re.compile(r"^[A-Za-z0-9]+\.attempt\d+\.(spec|result)\.json$")


def clean_queue(
    *,
    queue_dir: Optional[Path] = None,
    older_than_days: int = 7,
    dry_run: bool = False,
    now: Optional[float] = None,
) -> dict:
    """Sweep ``maf/mcp_queue/{tid}.attempt{N}.{spec,result}.json`` files
    older than ``older_than_days`` off disk.

    The .gitignore (V9.10 C) hides these from ``git status`` but they
    still accumulate locally — 44 files after V9.7-V9.9 alone. This
    helper deletes the old ones; recent files (within the cutoff) are
    kept so a user can still `pump()` against an in-flight spec or
    inspect a fresh result.

    Args:
      queue_dir: defaults to ``MAF_ROOT/mcp_queue``.
      older_than_days: files modified more than N days ago are deleted.
        Default 7. Pass 0 to delete everything.
      dry_run: when True, only return the plan, no deletes.
      now: epoch seconds override (test seam).

    Returns:
      ``{
        "queue_dir": str,
        "older_than_days": int,
        "scanned": int,         # total queue-shape files seen
        "would_delete": [name, ...],
        "deleted": [name, ...], # empty in dry_run
        "kept": [name, ...],    # too recent to delete
        "skipped": [{name, reason}],  # not queue-shape; ignored
      }``
    """
    if queue_dir is None:
        queue_dir = _paths.MAF_ROOT / "mcp_queue"
    if now is None:
        now = time.time()
    cutoff = now - older_than_days * 86400.0

    result = {
        "queue_dir": str(queue_dir),
        "older_than_days": older_than_days,
        "scanned": 0,
        "would_delete": [],
        "deleted": [],
        "kept": [],
        "skipped": [],
    }
    if not queue_dir.exists() or not queue_dir.is_dir():
        return result

    for p in sorted(queue_dir.iterdir()):
        if not p.is_file():
            continue
        if not _QUEUE_FILE_RE.match(p.name):
            # .gitignore, README, anything else — leave it.
            result["skipped"].append({"name": p.name, "reason": "not queue-shape"})
            continue
        result["scanned"] += 1
        try:
            mtime = p.stat().st_mtime
        except OSError:
            result["skipped"].append({"name": p.name, "reason": "stat failed"})
            continue
        if mtime > cutoff:
            result["kept"].append(p.name)
            continue
        result["would_delete"].append(p.name)
        if not dry_run:
            try:
                p.unlink()
                result["deleted"].append(p.name)
            except OSError as exc:
                result["skipped"].append({"name": p.name, "reason": f"unlink failed: {exc}"})

    return result
