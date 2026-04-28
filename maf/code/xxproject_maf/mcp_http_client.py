"""HTTP adapter for sending approved MAF MCP plans to the O3DE Editor MCP server."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping
from urllib import error, request

from .editor_mcp_bridge import EditorMCPPlan
from .env_loader import load_env_files


DEFAULT_EDITOR_MCP_HTTP_URL = "http://127.0.0.1:8765/mcp"


@dataclass(frozen=True)
class MCPHttpResponse:
    status_code: int
    body: Mapping[str, Any]


class MCPHttpClientAdapter:
    """Small stdlib HTTP client for the first O3DE Editor MCP transport.

    The exact Editor-side route can still change. This adapter sends a stable JSON
    payload so the future Editor MCP server only needs to implement one endpoint.
    """

    def __init__(self, base_url: str | None = None, *, timeout_seconds: float = 30.0, env_file: str | Path | None = None) -> None:
        load_env_files(env_file)
        self.base_url = (base_url or os.environ.get("O3DE_MCP_HTTP_URL") or DEFAULT_EDITOR_MCP_HTTP_URL).rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.api_key = os.environ.get("O3DE_MCP_HTTP_API_KEY")

    def build_payload(self, plan: EditorMCPPlan) -> dict[str, Any]:
        data = plan.to_dict()
        return {
            "operation_id": data["operation_id"],
            "actor": data["actor"],
            "tool": data["tool"],
            "dry_run": data["dry_run"],
            "arguments": data["tool_arguments"],
            "risk": data["risk"],
            "approval": data["approval"],
            "validation_notes": data["validation_notes"],
            "confirmation_questions": data["confirmation_questions"],
        }

    def post_plan(self, plan: EditorMCPPlan, *, endpoint: str = "/tools/call") -> MCPHttpResponse:
        url = f"{self.base_url}{endpoint}"
        payload = json.dumps(self.build_payload(plan), ensure_ascii=False).encode("utf-8")
        headers = {"Content-Type": "application/json; charset=utf-8"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        req = request.Request(url, data=payload, headers=headers, method="POST")
        try:
            with request.urlopen(req, timeout=self.timeout_seconds) as response:
                body_bytes = response.read()
                body = json.loads(body_bytes.decode("utf-8")) if body_bytes else {}
                return MCPHttpResponse(status_code=response.status, body=body)
        except error.HTTPError as exc:
            body_bytes = exc.read()
            body = json.loads(body_bytes.decode("utf-8")) if body_bytes else {"error": str(exc)}
            return MCPHttpResponse(status_code=exc.code, body=body)