#!/usr/bin/env python3
"""
SHADOWPROMPT MCP Server — entrypoint script.

Run directly:
    python scripts/mcp_server.py

Or via the installed console script:
    shadowprompt-mcp

Used by Claude Code, Cursor, Windsurf, Cline via mcp.json config.
"""
import os
import sys

# Ensure repo root is on path when running as a script
repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

from src.mcp.server import run

if __name__ == "__main__":
    run()
