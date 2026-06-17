"""
SHADOWPROMPT MCP Server — Model Context Protocol over stdio (JSON-RPC 2.0).

Implements the MCP spec (2024-11-05) subset required for tool use:
  initialize / initialized
  tools/list
  tools/call

Compatible with: Claude Code, Cursor, Windsurf, Cline, Continue.

Usage:
    python -m src.mcp.server          # from repo root
    python scripts/mcp_server.py      # convenience wrapper
"""

from __future__ import annotations

import json
import sys
import traceback
from typing import Any

from .tools import TOOL_REGISTRY, ToolError


# ── Protocol constants ───────────────────────────────────────────────────────

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {
    "name": "shadowprompt",
    "version": "1.5.0",
}


# ── JSON-RPC helpers ─────────────────────────────────────────────────────────

def _ok(id: Any, result: Any) -> dict:
    return {"jsonrpc": "2.0", "id": id, "result": result}


def _err(id: Any, code: int, message: str, data: Any = None) -> dict:
    e: dict = {"code": code, "message": message}
    if data is not None:
        e["data"] = data
    return {"jsonrpc": "2.0", "id": id, "error": e}


def _send(obj: dict) -> None:
    line = json.dumps(obj, ensure_ascii=False)
    sys.stdout.write(line + "\n")
    sys.stdout.flush()


def _log(msg: str) -> None:
    """Write debug messages to stderr so they don't corrupt the stdio transport."""
    print(f"[shadowprompt-mcp] {msg}", file=sys.stderr)


# ── Request handlers ─────────────────────────────────────────────────────────

def _handle_initialize(id: Any, params: dict) -> dict:
    client_version = params.get("protocolVersion", "unknown")
    _log(f"Client protocol version: {client_version}")
    return _ok(id, {
        "protocolVersion": PROTOCOL_VERSION,
        "capabilities": {"tools": {}},
        "serverInfo": SERVER_INFO,
        "instructions": (
            "SHADOWPROMPT — AI system prompt transparency database. "
            "Search, retrieve, diff, and analyze leaked/disclosed system prompts "
            "from OpenAI, Anthropic, xAI, Google, Cursor, and 20+ other AI providers."
        ),
    })


def _handle_tools_list(id: Any) -> dict:
    tools = [
        {
            "name": name,
            "description": handler["description"],
            "inputSchema": handler["schema"],
        }
        for name, handler in TOOL_REGISTRY.items()
    ]
    return _ok(id, {"tools": tools})


def _handle_tools_call(id: Any, params: dict) -> dict:
    name = params.get("name", "")
    arguments = params.get("arguments", {})

    if name not in TOOL_REGISTRY:
        return _err(id, -32601, f"Unknown tool: {name}")

    handler = TOOL_REGISTRY[name]["fn"]
    try:
        result = handler(**arguments)
        # MCP expects content as a list of content blocks
        if isinstance(result, str):
            content = [{"type": "text", "text": result}]
        elif isinstance(result, dict) or isinstance(result, list):
            content = [{"type": "text", "text": json.dumps(result, indent=2, ensure_ascii=False)}]
        else:
            content = [{"type": "text", "text": str(result)}]
        return _ok(id, {"content": content, "isError": False})
    except ToolError as e:
        return _ok(id, {"content": [{"type": "text", "text": str(e)}], "isError": True})
    except Exception as e:
        _log(f"Unhandled error in tool '{name}': {traceback.format_exc()}")
        return _ok(id, {"content": [{"type": "text", "text": f"Internal error: {e}"}], "isError": True})


# ── Main dispatch loop ───────────────────────────────────────────────────────

def run() -> None:
    _log(f"SHADOWPROMPT MCP server v1.5.0 starting on stdio")
    _log(f"Tools: {list(TOOL_REGISTRY.keys())}")

    for raw_line in sys.stdin:
        raw_line = raw_line.strip()
        if not raw_line:
            continue

        try:
            msg = json.loads(raw_line)
        except json.JSONDecodeError as e:
            _send(_err(None, -32700, f"Parse error: {e}"))
            continue

        msg_id = msg.get("id")
        method = msg.get("method", "")
        params = msg.get("params", {})

        # Notifications (no id) — silently ignore
        if msg_id is None:
            _log(f"Notification: {method}")
            continue

        try:
            if method == "initialize":
                _send(_handle_initialize(msg_id, params))
            elif method == "initialized":
                pass  # notification, no response
            elif method == "tools/list":
                _send(_handle_tools_list(msg_id))
            elif method == "tools/call":
                _send(_handle_tools_call(msg_id, params))
            elif method == "ping":
                _send(_ok(msg_id, {}))
            else:
                _send(_err(msg_id, -32601, f"Method not found: {method}"))
        except Exception as e:
            _log(f"Handler exception: {traceback.format_exc()}")
            _send(_err(msg_id, -32603, f"Internal error: {e}"))


if __name__ == "__main__":
    run()
