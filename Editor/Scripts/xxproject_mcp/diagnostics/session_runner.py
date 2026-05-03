"""Editor-session bundle runner -- runs V9.10 E + F + V10 Phase 2
probes in safe order, captures per-probe pass/fail, prints a final
summary even if one probe crashes the Editor.

ASCII-only on purpose: this file gets exec()'d via open().read() in
the Editor Python Console. On Windows-CN systems open() defaults to
gbk encoding and chokes on em-dashes / arrows. Probe files we open
inside use explicit utf-8.

Order (cheapest / safest first; risky last):

  1. lua_asset_probe          (read-only catalog query, 0 mutation)
  2. lua_attach_probe         (creates V10_M2_LuaAttach entity + lua attach)
  3. prefab_probe             (creates Prefabs/V910_PrefabProbe.prefab)
  4. asset_lookup_probe       (V9.9 M3 crashed Editor here -- RUN LAST)
  5. playmode_smoke_probe     (greps Editor.log for V10 marker)

Each probe has its own log under ``user/log/xxproject_*.log``;
they survive even if probe 4 crashes the editor (which is exactly
what we're guarding against).

This runner adds a session-level summary log
``user/log/xxproject_session_summary.log`` recording start/end of
each probe. A crash in probe N -> the file's last line names probe N
as the suspect.

Run from Editor Python Console:

    exec(open(r"<project>/Editor/Scripts/xxproject_mcp/diagnostics/session_runner.py").read())

Probes are executed via ``exec(open(probe).read())`` rather than
imported -- same invocation form the user would use one-at-a-time,
preserves the per-probe log behavior, and avoids module-cache issues
across re-runs.
"""
from __future__ import annotations

import os
import time
import traceback


_PROBES = (
    "lua_asset_probe.py",
    "lua_attach_probe.py",
    "prefab_probe.py",
    "asset_lookup_probe.py",
    "playmode_smoke_probe.py",
)


def _resolve_here():
    """Locate the diagnostics directory.

    `exec(open(file).read())` strips __file__ from the globals, so we
    can't rely on it. Anchor off the `xxproject_mcp` package instead
    (it was imported by the user's reload_tools() before this runner).
    """
    try:
        return os.path.dirname(os.path.abspath(__file__))    # imported path
    except NameError:
        pass
    import xxproject_mcp as _pkg
    return os.path.join(os.path.dirname(os.path.abspath(_pkg.__file__)), "diagnostics")


def _setup():
    here = _resolve_here()
    project_root = os.path.abspath(os.path.join(here, "..", "..", "..", ".."))
    log_dir = os.path.join(project_root, "user", "log")
    os.makedirs(log_dir, exist_ok=True)
    summary_path = os.path.join(log_dir, "xxproject_session_summary.log")
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write(f"[{time.strftime('%H:%M:%S')}] session runner started\n")
        f.write(f"  diagnostics dir: {here}\n")
        f.write(f"  probe order: {' -> '.join(_PROBES)}\n\n")
    return here, summary_path


def _summary_log(summary_path, msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}\n"
    print(line.rstrip())
    with open(summary_path, "a", encoding="utf-8") as f:
        f.write(line)
        f.flush()
        try:
            os.fsync(f.fileno())
        except OSError:
            pass


def _run_probe(probe_path, summary_path):
    name = os.path.basename(probe_path)
    _summary_log(summary_path, f">>> START {name}")
    try:
        with open(probe_path, "r", encoding="utf-8") as f:
            src = f.read()
        # Each probe expects to be the toplevel script, so give it a
        # fresh globals dict (its `run_all()` calls fire at the bottom).
        probe_globals = {"__name__": "__probe__", "__file__": probe_path}
        exec(compile(src, probe_path, "exec"), probe_globals, probe_globals)
        _summary_log(summary_path, f"<<< END {name} (returned cleanly)")
        return True
    except SystemExit as exc:
        _summary_log(summary_path, f"<<< END {name} (SystemExit {exc.code})")
        return False
    except Exception as exc:    # noqa: BLE001
        _summary_log(summary_path, f"!!! {name} raised {type(exc).__name__}: {exc}")
        for ln in traceback.format_exc().splitlines():
            _summary_log(summary_path, f"    {ln}")
        return False


def run_all():
    here, summary_path = _setup()

    results = {}
    for probe_name in _PROBES:
        probe_path = os.path.join(here, probe_name)
        if not os.path.exists(probe_path):
            _summary_log(summary_path, f"SKIP {probe_name} -- file missing at {probe_path}")
            results[probe_name] = "missing"
            continue
        ok = _run_probe(probe_path, summary_path)
        results[probe_name] = "ok" if ok else "raised"
        # Brief gap so logs flush before the next probe steps on shared state.
        time.sleep(0.5)

    _summary_log(summary_path, "")
    _summary_log(summary_path, "=== SESSION SUMMARY ===")
    for name, status in results.items():
        _summary_log(summary_path, f"  {name:30s}  {status}")
    _summary_log(summary_path, "")
    _summary_log(summary_path, "Per-probe details: user/log/xxproject_*.log")
    _summary_log(summary_path, "If asset_lookup_probe crashed Editor, the")
    _summary_log(summary_path, "summary above shows the last completed probe.")


run_all()
