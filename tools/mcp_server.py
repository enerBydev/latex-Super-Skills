#!/usr/bin/env python3
"""Servidor MCP (stdio, JSON-RPC) que expone la base de conocimiento LaTeX.

Herramientas: kb_search, kb_get, kb_status, kb_cite.
No escribe en stdout nada que no sea un mensaje JSON-RPC.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kbstack import config, metrics, registry, search, store  # noqa: E402

SUPPORTED_VERSIONS = ("2024-11-05", "2025-03-26", "2025-06-18")

TOOLS = [
    {
        "name": "kb_search",
        "description": "Busca en la base de conocimiento LaTeX (índice FTS5) y devuelve fragmentos con procedencia.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Términos de búsqueda"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 8},
            },
            "required": ["query"],
        },
    },
    {
        "name": "kb_get",
        "description": "Recupera un documento indexado, opcionalmente filtrado por sección.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "doc_id": {"type": "string"},
                "section": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 20},
            },
            "required": ["doc_id"],
        },
    },
    {
        "name": "kb_status",
        "description": "Estado de frescura de las fuentes registradas y del índice.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "kb_cite",
        "description": "Devuelve la cita completa (título, URL, licencia, versión, sha256) de un documento.",
        "inputSchema": {
            "type": "object",
            "properties": {"doc_id": {"type": "string"}},
            "required": ["doc_id"],
        },
    },
]


class McpError(RuntimeError):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


def _call_tool(name: str, arguments: dict) -> dict:
    cfg = config.load()
    if name == "kb_search":
        conn = store.connect_readonly(cfg)
        if conn is None:
            raise McpError(-32000, "índice no disponible: ejecuta latexkb sync/index")
        try:
            rows = search.search(conn, str(arguments.get("query", "")), limit=int(arguments.get("limit", 8)))
        finally:
            conn.close()
        return {"query": arguments.get("query", ""), "results": rows}
    if name == "kb_get":
        conn = store.connect_readonly(cfg)
        if conn is None:
            raise McpError(-32000, "índice no disponible: ejecuta latexkb sync/index")
        try:
            bundle = search.document_bundle(
                conn,
                str(arguments["doc_id"]),
                section=arguments.get("section"),
                limit=int(arguments.get("limit", 20)),
            )
        finally:
            conn.close()
        if bundle is None:
            raise McpError(-32001, f"documento no indexado: {arguments['doc_id']}")
        return bundle
    if name == "kb_status":
        sources = registry.load_registry(cfg)
        lock = registry.load_lock(cfg)
        states = {}
        for src in sources:
            state = registry.source_state(src, lock["sources"].get(src.id))
            states[state] = states.get(state, 0) + 1
        return {
            "sources": len(sources),
            "locked": len(lock["sources"]),
            "states": states,
            "index_available": cfg.index_path.is_file(),
        }
    if name == "kb_cite":
        conn = store.connect_readonly(cfg)
        if conn is None:
            raise McpError(-32000, "índice no disponible: ejecuta latexkb sync/index")
        try:
            citation = search.citation(conn, str(arguments["doc_id"]))
        finally:
            conn.close()
        if citation is None:
            raise McpError(-32001, f"documento no indexado: {arguments['doc_id']}")
        return citation
    raise McpError(-32602, f"herramienta desconocida: {name}")


def handle(message: dict) -> dict | None:
    method = message.get("method")
    msg_id = message.get("id")
    params = message.get("params") or {}
    if method == "initialize":
        requested = params.get("protocolVersion")
        version = requested if requested in SUPPORTED_VERSIONS else SUPPORTED_VERSIONS[-1]
        cfg = config.load()
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": version,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "latex-kb", "version": cfg.version},
            },
        }
    if method in ("notifications/initialized", "notifications/cancelled"):
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        try:
            result = _call_tool(str(name), arguments)
            text = json.dumps(result, ensure_ascii=False)
            payload = {"content": [{"type": "text", "text": text}], "isError": False}
        except McpError as exc:
            payload = {"content": [{"type": "text", "text": str(exc)}], "isError": True}
        except Exception as exc:  # noqa: BLE001 - el tool no tumba el servidor
            payload = {
                "content": [{"type": "text", "text": f"{type(exc).__name__}: {exc}"}],
                "isError": True,
            }
        return {"jsonrpc": "2.0", "id": msg_id, "result": payload}
    return {
        "jsonrpc": "2.0",
        "id": msg_id,
        "error": {"code": -32601, "message": f"método no soportado: {method}"},
    }


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError as exc:
            response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"JSON inválido: {exc}"},
            }
        else:
            try:
                response = handle(message) if isinstance(message, dict) else {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32600, "message": "mensaje inválido"},
                }
            except Exception as exc:  # noqa: BLE001 - error JSON-RPC controlado
                response = {
                    "jsonrpc": "2.0",
                    "id": message.get("id") if isinstance(message, dict) else None,
                    "error": {"code": -32603, "message": f"error interno: {exc}"},
                }
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
