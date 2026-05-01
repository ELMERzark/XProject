# xxproject_mcp — Editor-side MCP server

Exposes scene-construction tools (entity / component / prefab / batch)
over HTTP so MAF specialists can drive a running O3DE Editor without
writing per-task Python script files.

The matching client is in
[`maf/code/xxproject_maf/tools/mcp.py`](../../../maf/code/xxproject_maf/tools/mcp.py).

## Architecture

```
┌──────────────────── Editor process ──────────────────────┐
│                                                          │
│  HTTP listener thread  ←──── POST /mcp/call ─────────    │
│       │                                          ↑       │
│       │  enqueue                                 │       │
│       ↓                                          │       │
│  GLOBAL_DISPATCHER (queue)                       │       │
│       │                                          │       │
│       │  drain_once() each tick                  │       │
│       ↓                                          │       │
│  Editor MAIN thread                              │       │
│       │                                          │       │
│       │  azlmbr.editor.* / azlmbr.entity.*       │       │
│       │                                          │       │
│       └─── result / error ──── threading.Event ──┘       │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

`azlmbr.*` is **not** thread-safe. Listener thread only marshals; the
Editor's `TickBus` handler drains the queue from the main thread.

## Manual install (Editor menu mode)

The user explicitly chose menu-driven manual start (no auto-boot on
Editor launch). To bring the server up:

1. Open the project in O3DE Editor.
2. Open the Python console: **Tools → Other → Python Console**.
3. Once per Editor session, install the menu:

   ```python
   import xxproject_mcp.editor_menu as m
   m.register_menu()
   ```

4. Use the new menu items:

   - **XXProject → Start MCP Server** — opens listener on `127.0.0.1:18722`
   - **XXProject → Stop MCP Server**
   - **XXProject → MCP Status**

If your Editor build doesn't expose `ActionManager` (older versions),
`register_menu()` prints a fallback hint with manual driver commands:

```python
import xxproject_mcp.bootstrap as b
b.start_server()
b.server_status()
b.stop_server()
```

## Verifying

From a separate shell:

```bash
curl http://127.0.0.1:18722/health
# → {"ok": true, "pending": 0, "tools": 14}

curl -X POST http://127.0.0.1:18722/mcp/call \
     -H "Content-Type: application/json" \
     -d '{"tool": "ping", "args": {}}'
# → {"ok": true, "result": {"version": "0.1.0", "echo": {}}}

curl -X POST http://127.0.0.1:18722/mcp/call \
     -H "Content-Type: application/json" \
     -d '{"tool": "list_tools", "args": {}}'
# → {"ok": true, "result": [{"name": "batch_run", ...}, ...]}
```

## Tool surface (v0)

| family | tool | requires Editor main thread |
|---|---|---|
| meta | `ping` / `list_tools` | no (inline) |
| entity | `entity_create` / `entity_destroy` / `entity_set_parent` / `entity_set_transform` / `entity_find_by_name` / `entity_list` | yes |
| component | `component_add` / `component_remove` / `component_set_property` / `component_get_properties` / `component_list_types` | yes |
| batch | `batch_run` | yes |

Add new tools by dropping a module in `tools/` and decorating functions
with `@mcp_tool("name", summary="...")`.

### Big-picture: large-scale map building

For maps with hundreds/thousands of entities, **always use `batch_run`**:

```json
POST /mcp/call
{
  "tool": "batch_run",
  "args": {
    "ops": [
      {"tool": "entity_create", "args": {"name": "Spawn"}},
      {"tool": "entity_create", "args": {"name": "Wall_A", "position": [10, 0, 0]}},
      {"tool": "entity_create", "args": {"name": "Wall_B", "position": [20, 0, 0]}},
      {"tool": "component_add",  "args": {"entity_id": "...", "component_type": "MeshComponent"}}
    ],
    "stop_on_error": false
  }
}
```

One HTTP round-trip → all ops run sequentially on the main thread. With
`stop_on_error=false`, partial successes are reported per-op and the
caller can correlate index → outcome.

## Wire format

```
POST /mcp/call
  body: {"tool": "<name>", "args": {...}}
  200:  {"ok": true,  "result": <any>}
  200:  {"ok": false, "error": "<msg>"}     ← tool ran but refused
  400:  {"ok": false, "error": "..."}        ← bad request shape
  404:  {"ok": false, "error": "..."}        ← unknown tool / route
  500:  {"ok": false, "error": "..."}        ← uncaught exception

GET /health
  200:  {"ok": true, "pending": <int>, "tools": <int>}
```

Identifiers across the wire:

- Entity ids — opaque decimal strings (`"42"`)
- Component ids — opaque decimal strings
- Vector3 — `[x, y, z]` floats
- Quaternion — `[x, y, z, w]` floats (planned)
- Color — `[r, g, b, a]` 0..1 floats (planned)

## Testing (outside Editor)

Tests use a fake `azlmbr` stub via `_azlmbr_shim.set_for_tests()` so
they run in plain `pytest` without the Editor:

```bash
cd <project_root>
PYTHONPATH=Editor/Scripts \
  ./maf_venv/Scripts/python.exe -m pytest Editor/Scripts/xxproject_mcp/tests/ -q
```

What the tests cover:
- `test_registry.py` — `@mcp_tool` decorator + lookup
- `test_dispatch.py` — main-thread queue marshalling, timeouts, errors
- `test_server.py` — full HTTP path on an ephemeral port
- `test_batch.py` — `batch_run` semantics (stop_on_error, nested rejection, etc.)
- `test_entity_tools.py` / `test_component_tools.py` — tool surface vs the
  fake azlmbr buses

What the tests do **not** cover:
- Real `azlmbr` bus signatures (they evolve between O3DE versions; the
  fake stub matches the call shape we expect, the engine integration
  is verified live)
- Performance under load (single-threaded `HTTPServer` is plenty for
  one MAF run; batch is the path for large maps)

## Roadmap

- v0 (this commit) — server skeleton + entity/component/batch tools +
  Editor menu hook
- v1 — prefab tools (`prefab_instantiate` / `prefab_save_from_entity`)
- v2 — level tools (`level_create_new` / `level_save` / `level_open`)
- v3 — wire MCP into MAF specialists (`level_designer` role) so they
  can actually call into a live Editor
