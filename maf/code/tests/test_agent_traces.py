"""Tests for agent_traces (raw prompt/output dumper)."""
from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from xxproject_maf.agent_traces import (
    Trace,
    TraceMeta,
    iter_recent,
    list_traces,
    read_trace,
    record_trace,
)


# --- record_trace ---


def test_record_writes_file_and_returns_path(tmp_path: Path):
    p = record_trace(
        agent_role="GameplayProgrammerAgent",
        task_id="T1abc",
        prompt="implement player movement",
        output="here is the spec...",
        traces_dir=tmp_path,
    )
    assert p.exists()
    assert p.parent == tmp_path.resolve()
    name = p.name
    assert "GameplayProgrammerAgent" in name
    assert "T1abc" in name
    assert name.endswith(".md")


def test_record_filename_is_sortable_by_timestamp(tmp_path: Path):
    p1 = record_trace(
        agent_role="A", task_id="T1", prompt="p1", output="o1", traces_dir=tmp_path
    )
    time.sleep(1.05)  # filename precision is per-second; ensure 2 distinct timestamps
    p2 = record_trace(
        agent_role="A", task_id="T1", prompt="p2", output="o2", traces_dir=tmp_path
    )
    assert sorted([p1.name, p2.name]) == [p1.name, p2.name]


def test_record_handles_collision_within_same_second(tmp_path: Path):
    # Two traces back-to-back within the same UTC second -> filename suffix "-1".
    p1 = record_trace(
        agent_role="A", task_id="T1", prompt="x", output="y", traces_dir=tmp_path
    )
    p2 = record_trace(
        agent_role="A", task_id="T1", prompt="x2", output="y2", traces_dir=tmp_path
    )
    assert p1 != p2
    assert p1.exists() and p2.exists()


def test_record_writes_utf8_crlf_no_bom(tmp_path: Path):
    p = record_trace(
        agent_role="A", task_id="T1", prompt="hi", output="bye", traces_dir=tmp_path
    )
    data = p.read_bytes()
    assert not data.startswith(b"\xef\xbb\xbf")
    assert b"\r\n" in data
    # No bare LF.
    n = len(data)
    for i, b in enumerate(data):
        if b == 0x0A:
            assert i > 0 and data[i - 1] == 0x0D, f"bare LF at {i}"


def test_record_handles_chinese_content(tmp_path: Path):
    p = record_trace(
        agent_role="GameplayDesignerAgent",
        task_id="T_zh",
        prompt="实现 cube 主角的移动",
        output="设计：WASD + 跳跃",
        notes="中文备注",
        traces_dir=tmp_path,
    )
    text = p.read_text(encoding="utf-8-sig")
    assert "实现 cube 主角的移动" in text
    assert "设计：WASD + 跳跃" in text
    assert "中文备注" in text


def test_record_header_is_valid_json(tmp_path: Path):
    p = record_trace(
        agent_role="A", task_id="T1", prompt="p", output="o",
        feature_id="F1", attempt=2,
        extras={"build_log": "reports/build/T1/full.log"},
        traces_dir=tmp_path,
    )
    text = p.read_text(encoding="utf-8-sig")
    assert text.startswith("<!-- maf-trace v1\n")
    end = text.index("-->\n")
    blob = text[len("<!-- maf-trace v1\n"):end].strip()
    meta = json.loads(blob)
    assert meta["task_id"] == "T1"
    assert meta["feature_id"] == "F1"
    assert meta["attempt"] == 2
    assert meta["extras"] == {"build_log": "reports/build/T1/full.log"}


def test_record_safe_filename_strips_special_chars(tmp_path: Path):
    p = record_trace(
        agent_role="bad/role:name",  # forbidden chars in many filesystems
        task_id="T@#$%^",
        prompt="x", output="y",
        traces_dir=tmp_path,
    )
    # Filename must be filesystem-safe.
    for forbidden in ("/", ":", "@", "#", "$", "%", "^"):
        assert forbidden not in p.name


def test_record_empty_prompt_or_output_kept_as_placeholder(tmp_path: Path):
    p = record_trace(
        agent_role="A", task_id="T1", prompt="", output="", traces_dir=tmp_path
    )
    text = p.read_text(encoding="utf-8-sig")
    assert "(empty)" in text


def test_record_omits_notes_section_when_blank(tmp_path: Path):
    p = record_trace(agent_role="A", task_id="T1", prompt="p", output="o", traces_dir=tmp_path)
    text = p.read_text(encoding="utf-8-sig")
    assert "## Notes" not in text


# --- list_traces ---


def test_list_traces_empty(tmp_path: Path):
    assert list_traces(traces_dir=tmp_path) == []


def test_list_traces_returns_metadata(tmp_path: Path):
    record_trace(agent_role="A", task_id="T1", prompt="p", output="o", traces_dir=tmp_path)
    record_trace(agent_role="B", task_id="T2", prompt="p", output="o", traces_dir=tmp_path)
    metas = list_traces(traces_dir=tmp_path)
    assert len(metas) == 2
    by_task = {m.task_id: m for m in metas}
    assert by_task["T1"].agent_role == "A"
    assert by_task["T2"].agent_role == "B"


def test_list_traces_filter_by_task(tmp_path: Path):
    record_trace(agent_role="A", task_id="T1", prompt="p", output="o", traces_dir=tmp_path)
    record_trace(agent_role="A", task_id="T2", prompt="p", output="o", traces_dir=tmp_path)
    only_t1 = list_traces(task_id="T1", traces_dir=tmp_path)
    assert len(only_t1) == 1
    assert only_t1[0].task_id == "T1"


def test_list_traces_filter_by_role(tmp_path: Path):
    record_trace(agent_role="GP", task_id="T1", prompt="p", output="o", traces_dir=tmp_path)
    record_trace(agent_role="EI", task_id="T1", prompt="p", output="o", traces_dir=tmp_path)
    only_gp = list_traces(agent_role="GP", traces_dir=tmp_path)
    assert len(only_gp) == 1
    assert only_gp[0].agent_role == "GP"


def test_list_traces_skips_non_md_files(tmp_path: Path):
    record_trace(agent_role="A", task_id="T1", prompt="p", output="o", traces_dir=tmp_path)
    (tmp_path / "garbage.txt").write_text("not a trace", encoding="utf-8")
    metas = list_traces(traces_dir=tmp_path)
    assert len(metas) == 1


def test_list_traces_skips_malformed_files(tmp_path: Path):
    (tmp_path / "broken.md").write_text("no header here", encoding="utf-8")
    metas = list_traces(traces_dir=tmp_path)
    assert metas == []


# --- read_trace ---


def test_read_trace_round_trip(tmp_path: Path):
    p = record_trace(
        agent_role="A", task_id="T1",
        prompt="implement X",
        output="here is X",
        notes="success",
        feature_id="F1", attempt=1,
        traces_dir=tmp_path,
    )
    trace = read_trace(p)
    assert isinstance(trace, Trace)
    assert trace.meta.task_id == "T1"
    assert trace.meta.feature_id == "F1"
    assert trace.meta.attempt == 1
    assert "implement X" in trace.prompt
    assert "here is X" in trace.output
    assert "success" in trace.notes


def test_read_trace_missing_notes_returns_empty(tmp_path: Path):
    p = record_trace(agent_role="A", task_id="T1", prompt="p", output="o", traces_dir=tmp_path)
    trace = read_trace(p)
    assert trace.notes == ""


def test_read_trace_malformed_raises(tmp_path: Path):
    bad = tmp_path / "bad.md"
    bad.write_text("not a real trace", encoding="utf-8")
    with pytest.raises(ValueError, match="malformed"):
        read_trace(bad)


# --- iter_recent ---


def test_iter_recent_yields_newest_first(tmp_path: Path):
    record_trace(agent_role="A", task_id="T1", prompt="x", output="y", traces_dir=tmp_path)
    time.sleep(1.05)
    record_trace(agent_role="B", task_id="T2", prompt="x", output="y", traces_dir=tmp_path)
    metas = list(iter_recent(limit=10, traces_dir=tmp_path))
    assert len(metas) == 2
    # Newest (T2) should come first.
    assert metas[0].task_id == "T2"
    assert metas[1].task_id == "T1"


def test_iter_recent_respects_limit(tmp_path: Path):
    for i in range(5):
        record_trace(agent_role="A", task_id=f"T{i}", prompt="p", output="o", traces_dir=tmp_path)
    metas = list(iter_recent(limit=2, traces_dir=tmp_path))
    assert len(metas) == 2
