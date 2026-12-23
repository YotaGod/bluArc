#!/usr/bin/env python3
"""
bluarc v2.0.0 — Pure-Stdlib Stdio MCP Server
Exposes bluarc architecture tools to any MCP-compatible AI coding IDE or client
(Cursor, Claude Code, Claude Desktop, Windsurf, Cline, Antigravity, Zed, OpenCode).

Transport: Line-delimited JSON-RPC 2.0 over stdin/stdout (MCP 2024-11-05).
Dependencies: Pure Python 3 standard library.
"""

import io
import json
import sys
import argparse
import contextlib
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

import bluarc_paths

TOOLS = [
    {
        "name": "bluarc_status",
        "description": "Report bluarc architectural blueprint status, mode, tracked modules, and verification health.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Project root directory (default: workspace root)"}
            },
        },
    },
    {
        "name": "bluarc_init",
        "description": "Initialize bluarc architectural blueprint with multi-language auto-discovery.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Project root directory"},
                "distributed": {"type": "boolean", "description": "Initialize in distributed sub-blueprints mode"},
                "force": {"type": "boolean", "description": "Overwrite existing blueprint"},
            },
        },
    },
    {
        "name": "bluarc_validate",
        "description": "Validate blueprint structure, paths on disk, Mermaid syntax, and sub-blueprint integrity.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Project root or blueprint file path"},
                "check_files": {"type": "boolean", "description": "Verify referenced source paths exist on disk"},
                "check_staleness": {"type": "boolean", "description": "Check for modified unmapped files"},
                "strict": {"type": "boolean", "description": "Fail on warnings"},
            },
        },
    },
    {
        "name": "bluarc_drift",
        "description": "Run read-only architecture drift detection across all registered modules.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Project root directory"},
                "exceptions": {"type": "string", "description": "Comma-separated user-approved exception module names"},
            },
        },
    },
    {
        "name": "bluarc_analyze",
        "description": "Show hierarchical architecture context (Levels 1-4) for a specific module.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "module_name": {"type": "string", "description": "Module name or path to inspect"},
                "path": {"type": "string", "description": "Project root directory"},
            },
            "required": ["module_name"],
        },
    },
    {
        "name": "bluarc_dependencies",
        "description": "Extract dependency map edges for a module or the entire project.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Project root directory"},
                "module": {"type": "string", "description": "Optional module filter"},
            },
        },
    },
    {
        "name": "bluarc_visualize",
        "description": "Generate standalone architecture diagram (svg, dot, or mermaid).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Project root directory"},
                "format": {"type": "string", "enum": ["svg", "dot", "mermaid"], "description": "Output diagram format"},
                "output": {"type": "string", "description": "Optional custom output file path"},
            },
        },
    },
]


def _call_tool(name: str, args: dict, default_path: str) -> str:
    import importlib.util
    import bluarc as cli
    target_path = args.get("path") or default_path

    if name == "bluarc_status":
        buf = io.StringIO()
        ns = argparse.Namespace(path=target_path)
        with contextlib.redirect_stdout(buf):
            cli.cmd_status(ns)
        return buf.getvalue()

    if name == "bluarc_init":
        buf = io.StringIO()
        ns = argparse.Namespace(
            path=target_path,
            distributed=bool(args.get("distributed", False)),
            force=bool(args.get("force", False)),
        )
        with contextlib.redirect_stdout(buf):
            cli.cmd_init(ns)
        return buf.getvalue()

    if name == "bluarc_validate":
        val_script = CURRENT_DIR / "validate-blueprint.py"
        spec = importlib.util.spec_from_file_location("validate_blueprint", val_script)
        vb = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(vb)
        root = bluarc_paths.resolve_project_root(target_path)
        bp = bluarc_paths.get_blueprint_path(root) if Path(target_path).is_dir() else Path(target_path)
        res = vb.validate_blueprint(
            str(bp),
            check_files=bool(args.get("check_files", True)),
            check_staleness_flag=bool(args.get("check_staleness", False)),
            strict=bool(args.get("strict", False)),
        )
        return json.dumps(res, indent=2)

    if name == "bluarc_drift":
        buf = io.StringIO()
        ns = argparse.Namespace(
            path=target_path,
            exceptions=args.get("exceptions", ""),
            format="json",
        )
        with contextlib.redirect_stdout(buf):
            cli.cmd_drift(ns)
        return buf.getvalue()

    if name == "bluarc_analyze":
        buf = io.StringIO()
        ns = argparse.Namespace(
            path=target_path,
            module_name=args.get("module_name", ""),
        )
        with contextlib.redirect_stdout(buf):
            cli.cmd_analyze(ns)
        return buf.getvalue()

    if name == "bluarc_dependencies":
        buf = io.StringIO()
        ns = argparse.Namespace(
            path=target_path,
            module=args.get("module", ""),
            format="json",
        )
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            cli.cmd_dependencies(ns)
        return buf.getvalue()

    if name == "bluarc_visualize":
        import visualizer
        res = visualizer.export_visualization(
            project_root=target_path,
            fmt=args.get("format", "svg"),
            output_path=args.get("output", ""),
        )
        return json.dumps(res, indent=2)

    raise ValueError(f"Unknown tool: {name}")


def _send(msg: dict):
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


def serve_stdio(default_path: str = "."):
    """Run JSON-RPC 2.0 MCP server loop over stdin/stdout."""
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue

        req_id = req.get("id")
        method = req.get("method", "")
        params = req.get("params") or {}

        # Notifications have no id and expect no response
        if req_id is None:
            continue

        try:
            if method == "initialize":
                _send({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {"tools": {}},
                        "serverInfo": {"name": "bluarc-mcp", "version": "2.0.0"},
                    },
                })
            elif method == "tools/list":
                _send({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {"tools": TOOLS},
                })
            elif method == "tools/call":
                tname = params.get("name", "")
                targs = params.get("arguments") or {}
                output = _call_tool(tname, targs, default_path)
                _send({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": output}],
                        "isError": False,
                    },
                })
            elif method == "ping":
                _send({"jsonrpc": "2.0", "id": req_id, "result": {}})
            else:
                _send({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Method not found: {method}"},
                })
        except Exception as exc:
            _send({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Error executing {method}: {exc}"}],
                    "isError": True,
                },
            })


def main():
    parser = argparse.ArgumentParser(description="bluarc MCP stdio server")
    parser.add_argument("--path", default=".", help="Default project root directory")
    args = parser.parse_args()
    serve_stdio(default_path=args.path)


if __name__ == "__main__":
    main()
