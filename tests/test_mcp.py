"""Protocolo MCP sobre stdio (JSON-RPC)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from kbstack import config as kbconfig
from kbstack import store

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


def _resource_payload(response: dict) -> dict:
    return json.loads(response["result"]["contents"][0]["text"])


def _index_project(project: Path) -> None:
    env = {**os.environ, "LATEXKB_ROOT": str(project)}
    subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "kb.py"), "index"],
        cwd=project,
        env=env,
        check=True,
        capture_output=True,
        timeout=180,
    )


def test_mcp_resources_and_prompts(project):
    _index_project(project)
    responses = _run_mcp(
        project,
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2025-06-18", "capabilities": {}},
            },
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "resources/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "resources/templates/list"},
            {"jsonrpc": "2.0", "id": 4, "method": "resources/read", "params": {"uri": "kb://status"}},
            {"jsonrpc": "2.0", "id": 5, "method": "resources/read", "params": {"uri": "kb://sources"}},
            {
                "jsonrpc": "2.0",
                "id": 6,
                "method": "resources/read",
                "params": {"uri": "kb://sources/fixture-doc"},
            },
            {"jsonrpc": "2.0", "id": 7, "method": "resources/read", "params": {"uri": "kb://documents"}},
            {
                "jsonrpc": "2.0",
                "id": 8,
                "method": "resources/read",
                "params": {"uri": "kb://documents/fixture-doc"},
            },
            {
                "jsonrpc": "2.0",
                "id": 9,
                "method": "resources/read",
                "params": {"uri": "kb://documents/texlive-local%2Fguide.txt"},
            },
            {
                "jsonrpc": "2.0",
                "id": 10,
                "method": "resources/read",
                "params": {"uri": "kb://desconocido"},
            },
            {
                "jsonrpc": "2.0",
                "id": 11,
                "method": "resources/read",
                "params": {"uri": "kb://sources/no-existe"},
            },
            {
                "jsonrpc": "2.0",
                "id": 12,
                "method": "resources/read",
                "params": {"uri": "kb://documents/no-existe"},
            },
            {"jsonrpc": "2.0", "id": 13, "method": "prompts/list"},
            {
                "jsonrpc": "2.0",
                "id": 14,
                "method": "prompts/get",
                "params": {
                    "name": "kb_answer",
                    "arguments": {"question": "¿Cómo alineo una tabla?"},
                },
            },
            {
                "jsonrpc": "2.0",
                "id": 15,
                "method": "prompts/get",
                "params": {
                    "name": "kb_troubleshoot",
                    "arguments": {"error": "Undefined control sequence", "log": "\\foo"},
                },
            },
            {
                "jsonrpc": "2.0",
                "id": 16,
                "method": "prompts/get",
                "params": {"name": "kb_explain", "arguments": {"topic": "tabularray"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 17,
                "method": "prompts/get",
                "params": {"name": "kb_answer", "arguments": {}},
            },
            {
                "jsonrpc": "2.0",
                "id": 18,
                "method": "prompts/get",
                "params": {"name": "kb_inexistente", "arguments": {}},
            },
        ],
    )
    capabilities = responses[1]["result"]["capabilities"]
    assert {"tools", "resources", "prompts"} <= set(capabilities)
    assert capabilities["resources"]["listChanged"] is False
    assert {item["uri"] for item in responses[2]["result"]["resources"]} == {
        "kb://status",
        "kb://sources",
        "kb://documents",
    }
    assert {item["uriTemplate"] for item in responses[3]["result"]["resourceTemplates"]} == {
        "kb://sources/{source_id}",
        "kb://documents/{doc_id}",
    }
    status = _resource_payload(responses[4])
    assert status["index"]["available"] is True
    assert status["index"]["documents"] == 2
    assert status["registry"]["sources"] == 3
    assert status["registry"]["states"] == {"fresh": 1, "local": 1, "pointer": 1}
    sources = _resource_payload(responses[5])
    assert sources["count"] == 3
    assert [item["id"] for item in sources["sources"]] == [
        "fixture-book",
        "fixture-doc",
        "fixture-local",
    ]
    source = _resource_payload(responses[6])
    assert source["source"]["id"] == "fixture-doc"
    assert source["source"]["state"] == "fresh"
    assert source["lock"]["path"] == "corpus/raw/fixture-doc/manual.txt"
    documents = _resource_payload(responses[7])
    assert [item["doc_id"] for item in documents["documents"]] == [
        "fixture-doc",
        "texlive-local/guide.txt",
    ]
    document = _resource_payload(responses[8])
    assert document["document"]["doc_id"] == "fixture-doc"
    assert document["chunks"]
    assert document["truncated"] is False
    local_document = _resource_payload(responses[9])
    assert local_document["document"]["doc_id"] == "texlive-local/guide.txt"
    assert responses[10]["error"]["code"] == -32002
    assert responses[11]["error"]["code"] == -32002
    assert responses[12]["error"]["code"] == -32002
    prompts = responses[13]["result"]["prompts"]
    assert {item["name"] for item in prompts} == {
        "kb_answer",
        "kb_explain",
        "kb_troubleshoot",
        "kb_compare",
        "kb_cite",
    }
    answer = responses[14]["result"]["messages"][0]["content"]["text"]
    assert "¿Cómo alineo una tabla?" in answer
    assert "no inventes" in answer
    troubleshoot = responses[15]["result"]["messages"][0]["content"]["text"]
    assert "Undefined control sequence" in troubleshoot
    assert "\\foo" in troubleshoot
    explain = responses[16]["result"]["messages"][0]["content"]["text"]
    assert "Nivel: intermedio" in explain
    assert responses[17]["error"]["code"] == -32602
    assert responses[18]["error"]["code"] == -32602


def test_mcp_resources_without_index(project):
    responses = _run_mcp(
        project,
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2025-06-18", "capabilities": {}},
            },
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "resources/read", "params": {"uri": "kb://documents"}},
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "resources/read",
                "params": {"uri": "kb://documents/fixture-doc"},
            },
            {"jsonrpc": "2.0", "id": 4, "method": "resources/read", "params": {"uri": "kb://status"}},
            {"jsonrpc": "2.0", "id": 5, "method": "prompts/list"},
        ],
    )
    assert responses[2]["error"]["code"] == -32000
    assert "índice no disponible" in responses[2]["error"]["message"]
    assert responses[3]["error"]["code"] == -32000
    status = _resource_payload(responses[4])
    assert status["index"]["available"] is False
    assert "documents" not in status["index"]
    assert responses[5]["result"]["prompts"]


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


def _call(name: str, arguments: dict, msg_id: int = 1) -> dict:
    return {
        "jsonrpc": "2.0",
        "id": msg_id,
        "method": "tools/call",
        "params": {"name": name, "arguments": arguments},
    }


def test_mcp_bundled_fallback_without_index(project):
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
            _call("kb_search", {"query": "tabularray"}, 3),
            _call("kb_get", {"doc_id": "ref-00-fixture"}, 4),
            _call("kb_cite", {"doc_id": "ref-00-fixture"}, 5),
            _call("kb_get", {"doc_id": "no-existe"}, 6),
        ],
    )
    assert responses[1]["result"]["protocolVersion"] == "2025-06-18"
    assert responses[2]["result"] == {}

    payload = responses[3]["result"]
    assert payload["isError"] is False
    results = json.loads(payload["content"][0]["text"])["results"]
    assert results
    assert all(row["source"] == "bundled" for row in results)
    assert any(row["doc_id"] == "ref-00-fixture" for row in results)

    bundle = _payload(responses[4])
    assert bundle["source"] == "bundled"
    assert bundle["document"]["doc_id"] == "ref-00-fixture"
    assert bundle["chunks"]

    citation = _payload(responses[5])
    assert citation["source"] == "bundled"
    assert citation["sources"] == ["fixture-doc"]
    assert citation["license"] == "CC-BY-4.0"

    assert responses[6]["result"]["isError"] is True
    assert "no indexado" in responses[6]["result"]["content"][0]["text"]


def test_mcp_empty_index_falls_back_to_bundled(project):
    conn = store.connect(kbconfig.load(project))
    conn.close()

    responses = _run_mcp(project, [_call("kb_search", {"query": "tabularray"})])
    payload = responses[1]["result"]
    assert payload["isError"] is False
    assert json.loads(payload["content"][0]["text"])["results"]


def test_mcp_index_without_match_falls_back_to_bundled(project):
    manual = project / "corpus" / "raw" / "fixture-doc" / "manual.txt"
    manual.write_text("Python packaging notes: wheels only.\n", encoding="utf-8")
    _index_project(project)

    responses = _run_mcp(project, [_call("kb_search", {"query": "tabularray"})])
    payload = json.loads(responses[1]["result"]["content"][0]["text"])
    assert payload["mode"] == "bundled"
    assert payload["source"] == "bundled"
    assert payload["fallback"] == "fts"
    assert any(row["doc_id"] == "ref-00-fixture" for row in payload["results"])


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


def test_mcp_prompts_compare_cite_and_argument_errors(project):
    responses = _run_mcp(
        project,
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2025-06-18"},
            },
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "prompts/get",
                "params": {"name": "kb_compare", "arguments": {"options": "booktabs vs tabularray"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "prompts/get",
                "params": {
                    "name": "kb_compare",
                    "arguments": {"options": "a vs b", "criteria": "licencia"},
                },
            },
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "prompts/get",
                "params": {"name": "kb_cite", "arguments": {"doc_id": "fixture-doc"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "prompts/get",
                "params": {"name": "kb_answer", "arguments": {"question": 42}},
            },
            {
                "jsonrpc": "2.0",
                "id": 6,
                "method": "prompts/get",
                "params": {"name": "kb_answer", "arguments": {"question": "   "}},
            },
            {
                "jsonrpc": "2.0",
                "id": 7,
                "method": "prompts/get",
                "params": {"name": "kb_answer", "arguments": [1]},
            },
        ],
    )
    compare = responses[2]["result"]["messages"][0]["content"]["text"]
    assert "booktabs vs tabularray" in compare
    assert "robustez, rendimiento, mantenimiento y licencia" in compare
    assert "licencia" in responses[3]["result"]["messages"][0]["content"]["text"]
    cite = responses[4]["result"]["messages"][0]["content"]["text"]
    assert "Documento: fixture-doc" in cite
    assert responses[5]["error"]["code"] == -32602
    assert responses[6]["error"]["code"] == -32602
    assert responses[7]["error"]["code"] == -32602


def test_mcp_resource_registry_error(project):
    (project / "sources" / "registry.toml").write_text("[[source]\n", encoding="utf-8")

    responses = _run_mcp(
        project,
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "resources/read",
                "params": {"uri": "kb://status"},
            },
        ],
    )

    assert responses[1]["error"]["code"] == -32000
    assert "registry.toml" in responses[1]["error"]["message"]
