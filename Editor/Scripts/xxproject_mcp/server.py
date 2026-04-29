"""HTTP MCP server running inside O3DE Editor Python 3.10."""

from __future__ import annotations

import json
import select
import threading
import traceback
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse

from .asset_tools import handle_asset_import_plan, handle_scriptcanvas_generate
from .entity_tools import (
    handle_component_add,
    handle_component_set_property,
    handle_entity_create,
    handle_entity_rename,
)
from .level_tools import (
    handle_encounter_place,
    handle_level_blockout_generate,
    handle_level_save,
    handle_lighting_setup,
    handle_prefab_create,
)
from .material_tools import handle_material_set_properties
from .read_tools import (
    handle_asset_list,
    handle_component_describe,
    handle_editor_get_state,
    handle_entity_list,
    handle_log_read,
    handle_project_read_manifest,
)


TOOL_HANDLERS = {
    "o3de_project_read_manifest": handle_project_read_manifest,
    "o3de_editor_get_state": handle_editor_get_state,
    "o3de_entity_list": handle_entity_list,
    "o3de_component_describe": handle_component_describe,
    "o3de_asset_list": handle_asset_list,
    "o3de_log_read": handle_log_read,
    "o3de_entity_create": handle_entity_create,
    "o3de_entity_rename": handle_entity_rename,
    "o3de_component_add": handle_component_add,
    "o3de_component_set_property": handle_component_set_property,
    "o3de_prefab_create": handle_prefab_create,
    "o3de_level_save": handle_level_save,
    "o3de_level_blockout_generate": handle_level_blockout_generate,
    "o3de_encounter_place": handle_encounter_place,
    "o3de_lighting_setup": handle_lighting_setup,
    "o3de_material_set_properties": handle_material_set_properties,
    "o3de_asset_import_plan": handle_asset_import_plan,
    "o3de_scriptcanvas_generate": handle_scriptcanvas_generate,
}

_SERVER = None
_SERVER_PUMP = None
_SERVER_LOCK = threading.Lock()

DEFAULT_CONFIG = {
    "enabled": True,
    "host": "127.0.0.1",
    "port": 8765,
    "base_path": "/mcp",
    "api_key": "",
    "allow_execute_without_approval": False,
}


class _TickDrivenHTTPServer(HTTPServer):
    allow_reuse_address = True

    def get_request(self):
        request, client_address = super().get_request()
        request.settimeout(0.25)
        return request, client_address


class _EditorTickServerPump:
    def __init__(self, project_root, server):
        self._project_root = Path(project_root)
        self._server = server
        self._handler = None
        self._timer = None
        self._request_count = 0

    def start(self):
        try:
            from PySide2 import QtCore
            self._timer = QtCore.QTimer()
            self._timer.setInterval(20)
            self._timer.timeout.connect(lambda: self.on_tick(None))
            self._timer.start()
            _runtime_log(self._project_root, "HTTP MCP server pump connected to Qt QTimer")
            return
        except Exception as exc:
            _runtime_log(self._project_root, "Qt QTimer pump unavailable: {}".format(exc))

        try:
            import azlmbr.components
            self._handler = azlmbr.components.TickBusHandler()
            handler_source = "azlmbr.components.TickBusHandler"
        except Exception:
            import azlmbr.bus
            self._handler = azlmbr.bus.NotificationHandler("TickBus")
            handler_source = "azlmbr.bus.NotificationHandler(TickBus)"
        self._handler.connect()
        self._handler.add_callback("OnTick", self.on_tick)
        _runtime_log(self._project_root, "HTTP MCP server pump connected to TickBus via {}".format(handler_source))

    def stop(self):
        if self._timer is not None:
            self._timer.stop()
            self._timer = None
        if self._handler is not None:
            self._handler.disconnect()
            self._handler = None

    def on_tick(self, args):
        del args
        for _ in range(4):
            try:
                readable, _, _ = select.select([self._server], [], [], 0)
                if not readable:
                    return
                self._server._handle_request_noblock()
                self._request_count += 1
                if self._request_count <= 5:
                    _runtime_log(self._project_root, "HTTP MCP tick handled request {}".format(self._request_count))
            except Exception as exc:
                _runtime_log(self._project_root, "HTTP MCP tick failed: {}".format(exc))
                return


def _runtime_log(project_root, message):
    line = "[XXProject:MCP] {}".format(message)
    print(line)
    try:
        log_path = Path(project_root) / "maf" / "mcp" / "editor_mcp_runtime.log"
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with log_path.open("a", encoding="utf-8", newline="\r\n") as handle:
            handle.write("[{}] {}\n".format(timestamp, line))
    except Exception:
        pass


def _json_response(handler, status, body):
    payload = json.dumps(body, ensure_ascii=False, indent=2).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(payload)))
    handler.end_headers()
    handler.wfile.write(payload)


def _read_json(handler):
    length = int(handler.headers.get("Content-Length", "0") or "0")
    if length <= 0:
        return {}
    data = handler.rfile.read(length)
    return json.loads(data.decode("utf-8"))


def _load_config(project_root):
    config = dict(DEFAULT_CONFIG)
    path = Path(project_root) / "maf" / "mcp" / "editor_mcp_config.json"
    if path.exists():
        loaded = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(loaded, dict):
            config.update(loaded)
    return config


def _is_authorized(handler, config):
    api_key = str(config.get("api_key") or "")
    if not api_key:
        return True
    expected = "Bearer {}".format(api_key)
    return handler.headers.get("Authorization", "") == expected


def _make_handler(project_root, config):
    base_path = str(config.get("base_path") or "/mcp").rstrip("/")

    class XXProjectMCPRequestHandler(BaseHTTPRequestHandler):
        server_version = "XXProjectEditorMCP/0.1"

        def log_message(self, fmt, *args):
            _runtime_log(project_root, fmt % args)

        def do_GET(self):
            try:
                parsed = urlparse(self.path)
                _runtime_log(project_root, "GET {}".format(parsed.path))
                if parsed.path == base_path + "/health":
                    _json_response(self, 200, {
                        "status": "ok",
                        "service": "XXProject Editor MCP",
                        "python": "O3DE Editor Python 3.10",
                        "transport": "http",
                    })
                    return
                _json_response(self, 404, {"error": "unknown endpoint", "path": parsed.path})
            except Exception as exc:
                _runtime_log(project_root, "GET failed: {}".format(exc))
                _json_response(self, 500, {"error": str(exc), "traceback": traceback.format_exc()})

        def do_POST(self):
            parsed = urlparse(self.path)
            if parsed.path != base_path + "/tools/call":
                _json_response(self, 404, {"error": "unknown endpoint", "path": parsed.path})
                return
            if not _is_authorized(self, config):
                _json_response(self, 401, {"error": "unauthorized"})
                return
            try:
                payload = _read_json(self)
                result = dispatch_tool_call(payload, project_root, config)
                _json_response(self, 200, result)
            except Exception as exc:
                _json_response(self, 500, {
                    "error": str(exc),
                    "traceback": traceback.format_exc(),
                })

    return XXProjectMCPRequestHandler


def dispatch_tool_call(payload, project_root, config):
    tool = payload.get("tool")
    handler = TOOL_HANDLERS.get(tool)
    if handler is None:
        return {
            "status": "blocked",
            "error": "Unsupported tool: {}".format(tool),
            "operation_id": payload.get("operation_id"),
        }
    return handler(payload, project_root, config)


def start_from_project(project_root):
    global _SERVER, _SERVER_PUMP
    with _SERVER_LOCK:
        config = _load_config(project_root)
        host = str(config.get("host") or "127.0.0.1")
        port = int(config.get("port") or 8765)
        base_path = str(config.get("base_path") or "/mcp").rstrip("/")
        url = "http://{}:{}{}".format(host, port, base_path)

        if not config.get("enabled", True):
            return {"status": "disabled", "url": url}
        if _SERVER is not None:
            return {"status": "already_running", "url": url}

        handler_class = _make_handler(Path(project_root), config)
        _SERVER = _TickDrivenHTTPServer((host, port), handler_class)
        _SERVER_PUMP = _EditorTickServerPump(project_root, _SERVER)
        _SERVER_PUMP.start()
        return {"status": "started", "url": url}


def stop_server():
    global _SERVER, _SERVER_PUMP
    with _SERVER_LOCK:
        if _SERVER_PUMP is not None:
            _SERVER_PUMP.stop()
            _SERVER_PUMP = None
        if _SERVER is not None:
            _SERVER.server_close()
            _SERVER = None
