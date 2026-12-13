"""Protocolo MCP sobre stdio (JSON-RPC)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def _run_mcp(root: Path, messages: list[dict]) -> dict:
    env = {**os.environ, "LATEXKB_ROOT": str(root)}
    stdin = "\n".join(json.dumps(message) for message in messages) + "\n"
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "mcp_server.py")],
        input=stdin,
        text=True,
        capture_output=True,
        env=env,
        cwd=root,
        timeout=180,
    )
    assert proc.returncode == 0, proc.stderr
    return {message["id"]: message for message in map(json.loads, proc.stdout.splitlines()) if "id" in message}


def _payload(response: dict) -> dict:
    return json.loads(response["result"]["content"][0]["text"])


def test_mcp_full_flow(project):
    env = {**os.environ, "LATEXKB_ROOT": str(project)}
    subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "kb.py"), "index"],
        cwd=project,
        env=env,
        check=True,
        capture_output=True,
        timeout=180,
    )
    responses = _run_mcp(
        project,
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {},
                    "clientInfo": {"name": "test", "version": "1"},
                },
            },
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "kb_search", "arguments": {"query": "tabularray"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {"name": "kb_get", "arguments": {"doc_id": "fixture-doc"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {"name": "kb_status", "arguments": {}},
            },
            {
                "jsonrpc": "2.0",
                "id": 6,
                "method": "tools/call",
                "params": {"name": "kb_cite", "arguments": {"doc_id": "fixture-doc"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 7,
                "method": "tools/call",
                "params": {"name": "herramienta-inexistente", "arguments": {}},
            },
            {"jsonrpc": "2.0", "id": 9, "method": "metodo-inexistente"},
        ],
    )
    assert responses[1]["result"]["serverInfo"]["name"] == "latex-kb"
    assert responses[1]["result"]["protocolVersion"] == "2025-06-18"
    tools = {tool["name"] for tool in responses[2]["result"]["tools"]}
    assert {"kb_search", "kb_get", "kb_status", "kb_cite"} <= tools
    assert _payload(responses[3])["results"]
    assert _payload(responses[4])["document"]["doc_id"] == "fixture-doc"
    assert "states" in _payload(responses[5])
    assert _payload(responses[6])["doc_id"] == "fixture-doc"
    assert responses[7]["result"]["isError"] is True
    assert responses[9]["error"]["code"] == -32601


def test_mcp_invalid_json(project):
    env = {**os.environ, "LATEXKB_ROOT": str(project)}
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "mcp_server.py")],
        input="\n\nno-es-json\n",
        text=True,
        capture_output=True,
        env=env,
        timeout=60,
    )
    assert proc.returncode == 0
    response = json.loads(proc.stdout)
    assert response["error"]["code"] == -32700


def test_mcp_errors_without_index(project):
    responses = _run_mcp(
        project,
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "1999-01-01"},
            },
            {"jsonrpc": "2.0", "id": 2, "method": "ping"},
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "kb_search", "arguments": {"query": "x"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {"name": "kb_get", "arguments": {"doc_id": "x"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {"name": "kb_cite", "arguments": {"doc_id": "x"}},
            },
        ],
    )
    assert responses[1]["result"]["protocolVersion"] == "2025-06-18"
    assert responses[2]["result"] == {}
    for key in (3, 4, 5):
        assert responses[key]["result"]["isError"] is True
        assert "índice no disponible" in responses[key]["result"]["content"][0]["text"]


def test_mcp_unknown_documents_and_invalid_arguments(project):
    env = {**os.environ, "LATEXKB_ROOT": str(project)}
    subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "kb.py"), "index"],
        cwd=project,
        env=env,
        check=True,
        capture_output=True,
        timeout=180,
    )
    responses = _run_mcp(
        project,
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": "kb_get", "arguments": {"doc_id": "no-existe"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {"name": "kb_cite", "arguments": {"doc_id": "no-existe"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "kb_search", "arguments": {"query": "x", "limit": "no-int"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": [1],
            },
        ],
    )
    assert "no indexado" in responses[1]["result"]["content"][0]["text"]
    assert "no indexado" in responses[2]["result"]["content"][0]["text"]
    assert responses[3]["result"]["isError"] is True
    assert responses[4]["error"]["code"] == -32603


def test_mcp_rejects_non_object_message(project):
    env = {**os.environ, "LATEXKB_ROOT": str(project)}
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "mcp_server.py")],
        input="[1, 2]\n",
        text=True,
        capture_output=True,
        env=env,
        timeout=60,
    )
    assert proc.returncode == 0
    assert json.loads(proc.stdout)["error"]["code"] == -32600
