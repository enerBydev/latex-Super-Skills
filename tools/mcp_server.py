#!/usr/bin/env python3
"""Servidor MCP (stdio, JSON-RPC) que expone la base de conocimiento LaTeX.

Herramientas: kb_search, kb_get, kb_status, kb_cite.
Recursos: kb://status, kb://sources[/{source_id}], kb://documents[/{doc_id}].
Prompts: kb_answer, kb_explain, kb_troubleshoot, kb_compare, kb_cite.
No escribe en stdout nada que no sea un mensaje JSON-RPC.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kbstack import bundled, config, registry, search, store  # noqa: E402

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

RESOURCES = [
    {
        "uri": "kb://status",
        "name": "Estado de la base de conocimiento",
        "description": "Estado del registry, del lockfile y del índice (JSON determinista).",
        "mimeType": "application/json",
    },
    {
        "uri": "kb://sources",
        "name": "Catálogo de fuentes",
        "description": "Fuentes registradas con metadatos, licencia y estado de frescura.",
        "mimeType": "application/json",
    },
    {
        "uri": "kb://documents",
        "name": "Documentos indexados",
        "description": "Metadatos de los documentos del índice FTS5 (requiere índice).",
        "mimeType": "application/json",
    },
]

RESOURCE_TEMPLATES = [
    {
        "uriTemplate": "kb://sources/{source_id}",
        "name": "Fuente concreta",
        "description": "Una fuente del registry con su entrada del lockfile y su estado.",
        "mimeType": "application/json",
    },
    {
        "uriTemplate": "kb://documents/{doc_id}",
        "name": "Documento concreto",
        "description": "Documento indexado con procedencia y chunks (requiere índice).",
        "mimeType": "application/json",
    },
]

PROMPTS = [
    {
        "name": "kb_answer",
        "title": "Responder una pregunta LaTeX",
        "description": "Responde usando solo la base de conocimiento y cita cada afirmación.",
        "arguments": [
            {"name": "question", "description": "Pregunta LaTeX a responder", "required": True},
        ],
    },
    {
        "name": "kb_explain",
        "title": "Explicar un tema LaTeX",
        "description": "Explica un tema a partir de fragmentos recuperados, con procedencia.",
        "arguments": [
            {"name": "topic", "description": "Tema, paquete o comando a explicar", "required": True},
            {
                "name": "level",
                "description": "Nivel: introductorio, intermedio o avanzado",
                "required": False,
            },
        ],
    },
    {
        "name": "kb_troubleshoot",
        "title": "Diagnosticar un error LaTeX",
        "description": "Diagnostica un error con la base y separa lo verificado de las hipótesis.",
        "arguments": [
            {"name": "error", "description": "Mensaje de error o síntoma", "required": True},
            {"name": "log", "description": "Fragmento del log o del documento mínimo", "required": False},
        ],
    },
    {
        "name": "kb_compare",
        "title": "Comparar opciones LaTeX",
        "description": "Compara paquetes o enfoques con evidencia de la base, sin inventar.",
        "arguments": [
            {
                "name": "options",
                "description": "Opciones a comparar (p. ej. 'booktabs vs tabularray')",
                "required": True,
            },
            {"name": "criteria", "description": "Criterios de comparación", "required": False},
        ],
    },
    {
        "name": "kb_cite",
        "title": "Citar un documento",
        "description": "Produce la cita completa de un documento indexado o indica que no existe.",
        "arguments": [
            {"name": "doc_id", "description": "Identificador del documento", "required": True},
        ],
    },
]

DOCUMENT_CHUNK_LIMIT = 200


class McpError(RuntimeError):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


def _open_index(cfg: config.Config):
    """Índice en solo lectura solo si existe y tiene documentos.

    Un índice recién creado (vacío) no debe impedir el fallback a las
    referencias incluidas, igual que en la CLI.
    """
    conn = store.connect_readonly(cfg)
    if conn is None:
        return None
    if not store.has_documents(conn):
        conn.close()
        return None
    return conn


def _call_tool(name: str, arguments: dict) -> dict:
    cfg = config.load()
    if name == "kb_search":
        query = str(arguments.get("query", ""))
        limit = int(arguments.get("limit", 8))
        fallback = False
        conn = _open_index(cfg)
        if conn is None:
            rows = bundled.search_bundled(cfg, query, limit=limit)
            mode = "bundled"
        else:
            try:
                rows = search.search(conn, query, limit=limit)
            finally:
                conn.close()
            mode = "fts"
            if not rows:
                # Mismo criterio que la CLI: un índice que no cubre la consulta
                # no debe ocultar lo que sí viaja en el pack.
                rows = bundled.search_bundled(cfg, query, limit=limit)
                fallback = True
                mode = "bundled"
        payload = {"query": arguments.get("query", ""), "mode": mode, "results": rows}
        if fallback:
            payload["source"] = "bundled"
            payload["fallback"] = "fts"
        return payload
    if name == "kb_get":
        doc_id = str(arguments["doc_id"])
        section = arguments.get("section")
        limit = int(arguments.get("limit", 20))
        bundle = None
        conn = _open_index(cfg)
        if conn is not None:
            try:
                bundle = search.document_bundle(conn, doc_id, section=section, limit=limit)
            finally:
                conn.close()
        if bundle is None:
            bundle = bundled.document(cfg, doc_id, section=section, limit=limit)
        if bundle is None:
            raise McpError(-32001, f"documento no indexado: {doc_id}")
        return bundle
    if name == "kb_status":
        sources = registry.load_registry(cfg)
        lock = registry.load_lock(cfg)
        states: dict[str, int] = {}
        for src in sources:
            state = registry.source_state(src, lock["sources"].get(src.id), cfg.root)
            states[state] = states.get(state, 0) + 1
        return {
            "sources": len(sources),
            "locked": len(lock["sources"]),
            "states": states,
            "index_available": cfg.index_path.is_file(),
        }
    if name == "kb_cite":
        doc_id = str(arguments["doc_id"])
        citation = None
        conn = _open_index(cfg)
        if conn is not None:
            try:
                citation = search.citation(conn, doc_id)
            finally:
                conn.close()
        if citation is None:
            citation = bundled.citation(cfg, doc_id)
        if citation is None:
            raise McpError(-32001, f"documento no indexado: {doc_id}")
        return citation
    raise McpError(-32602, f"herramienta desconocida: {name}")


def _index_conn(cfg: config.Config):
    conn = store.connect_readonly(cfg)
    if conn is None:
        raise McpError(-32000, "índice no disponible: ejecuta latexkb sync/index")
    return conn


def _source_summary(src: registry.Source, entry: dict | None, root: Path) -> dict:
    entry = entry or {}
    return {
        "id": src.id,
        "title": src.title,
        "kind": src.kind,
        "url": src.url,
        "license": src.license,
        "priority": src.priority,
        "update": src.update,
        "packaging": src.packaging,
        "tags": list(src.tags),
        "state": registry.source_state(src, entry, root),
        "fetched_at": entry.get("fetched_at", ""),
        "sha256": entry.get("sha256", ""),
    }


def _status_payload(cfg: config.Config) -> dict:
    sources = registry.load_registry(cfg)
    lock = registry.load_lock(cfg)
    states: dict[str, int] = {}
    for src in sources:
        state = registry.source_state(src, lock["sources"].get(src.id), cfg.root)
        states[state] = states.get(state, 0) + 1
    payload: dict = {
        "server": {"name": "latex-kb", "version": cfg.version},
        "registry": {
            "sources": len(sources),
            "locked": len(lock["sources"]),
            "states": dict(sorted(states.items())),
        },
        "index": {"available": cfg.index_path.is_file()},
    }
    if cfg.index_path.is_file():
        conn = _index_conn(cfg)
        try:
            stats = store.stats(conn)
            payload["index"].update(
                {
                    **stats,
                    "schema_version": store.get_meta(conn, "schema_version"),
                    "built_at": store.get_meta(conn, "built_at"),
                }
            )
        finally:
            conn.close()
    return payload


def _sources_payload(cfg: config.Config) -> dict:
    sources = sorted(registry.load_registry(cfg), key=lambda src: src.id)
    lock = registry.load_lock(cfg)
    return {
        "count": len(sources),
        "sources": [_source_summary(src, lock["sources"].get(src.id), cfg.root) for src in sources],
    }


def _source_payload(cfg: config.Config, source_id: str) -> dict:
    sources = {src.id: src for src in registry.load_registry(cfg)}
    if source_id not in sources:
        raise McpError(-32002, f"fuente no registrada: {source_id}")
    lock = registry.load_lock(cfg)
    entry = lock["sources"].get(source_id) or {}
    return {
        "source": _source_summary(sources[source_id], entry, cfg.root),
        "lock": entry,
    }


def _documents_payload(cfg: config.Config) -> dict:
    conn = _index_conn(cfg)
    try:
        documents = store.list_documents(conn)
    finally:
        conn.close()
    return {"count": len(documents), "documents": documents}


def _document_payload(cfg: config.Config, doc_id: str) -> dict:
    conn = _index_conn(cfg)
    try:
        document = store.get_document(conn, doc_id)
        if document is None:
            raise McpError(-32002, f"documento no indexado: {doc_id}")
        total = conn.execute(
            "SELECT COUNT(*) FROM chunks WHERE doc_id = ?", (doc_id,)
        ).fetchone()[0]
        chunks = store.get_chunks(conn, doc_id, limit=DOCUMENT_CHUNK_LIMIT)
    finally:
        conn.close()
    return {
        "document": document,
        "chunks": chunks,
        "chunks_total": total,
        "truncated": total > len(chunks),
    }


def _read_resource(uri: str) -> dict:
    cfg = config.load()
    try:
        if uri == "kb://status":
            payload = _status_payload(cfg)
        elif uri == "kb://sources":
            payload = _sources_payload(cfg)
        elif uri.startswith("kb://sources/"):
            payload = _source_payload(cfg, unquote(uri[len("kb://sources/") :]))
        elif uri == "kb://documents":
            payload = _documents_payload(cfg)
        elif uri.startswith("kb://documents/"):
            payload = _document_payload(cfg, unquote(uri[len("kb://documents/") :]))
        else:
            raise McpError(-32002, f"recurso no encontrado: {uri}")
    except registry.RegistryError as exc:
        raise McpError(-32000, str(exc)) from exc
    return {
        "contents": [
            {
                "uri": uri,
                "mimeType": "application/json",
                "text": json.dumps(payload, ensure_ascii=False, indent=2),
            }
        ]
    }


def _argument(arguments: dict, name: str, required: bool) -> str:
    value = arguments.get(name)
    if value is None:
        if required:
            raise McpError(-32602, f"argumento obligatorio ausente: {name}")
        return ""
    if not isinstance(value, str):
        raise McpError(-32602, f"argumento inválido {name}: se espera un string")
    value = value.strip()
    if required and not value:
        raise McpError(-32602, f"argumento obligatorio vacío: {name}")
    return value


def _prompt_text(name: str, arguments: dict) -> tuple[str, str]:
    if name == "kb_answer":
        question = _argument(arguments, "question", True)
        text = (
            f"Pregunta: {question}\n\n"
            "Trabaja con la base de conocimiento LaTeX:\n"
            "1. Llama a kb_search con los términos clave; amplía con kb_get usando el doc_id de los resultados relevantes.\n"
            "2. Responde solo con lo respaldado por los fragmentos recuperados.\n"
            "3. Cita cada afirmación como [doc_id] y, cuando aporte, la sección.\n"
            "4. Si la base no cubre la pregunta, dilo explícitamente; no inventes comandos, paquetes ni opciones."
        )
        return "Respuesta basada en la base de conocimiento LaTeX", text
    if name == "kb_explain":
        topic = _argument(arguments, "topic", True)
        level = _argument(arguments, "level", False) or "intermedio"
        text = (
            f"Tema: {topic}\nNivel: {level}\n\n"
            "1. Busca el tema con kb_search y amplía con kb_get.\n"
            "2. Explica con ejemplos LaTeX mínimos solo si aparecen en el contexto recuperado.\n"
            "3. Separa lo verificado en la base de cualquier nota general y cita [doc_id].\n"
            "4. Si no hay material suficiente, dilo en vez de improvisar."
        )
        return "Explicación con procedencia", text
    if name == "kb_troubleshoot":
        error = _argument(arguments, "error", True)
        log = _argument(arguments, "log", False)
        log_block = f"\nFragmento de log:\n```\n{log}\n```\n" if log else ""
        text = (
            f"Error o síntoma: {error}\n{log_block}\n"
            "1. Busca el mensaje y sus palabras clave con kb_search; usa kb_get si hay un documento relevante.\n"
            "2. Propón causas ordenadas por probabilidad, marcando cuáles respalda la base y cuáles son hipótesis a verificar.\n"
            "3. Da un documento mínimo reproducible usando comandos documentados en el contexto o estándar.\n"
            "4. Cita [doc_id] cuando uses la base; no afirmes haber compilado nada."
        )
        return "Diagnóstico de error LaTeX", text
    if name == "kb_compare":
        options = _argument(arguments, "options", True)
        criteria = _argument(arguments, "criteria", False) or (
            "robustez, rendimiento, mantenimiento y licencia"
        )
        text = (
            f"Opciones a comparar: {options}\nCriterios: {criteria}\n\n"
            "1. Recupera evidencia de cada opción con kb_search y kb_get.\n"
            "2. Compara solo en los criterios con evidencia y marca cada fila con [doc_id].\n"
            "3. Concluye cuándo usar cada opción y qué no está cubierto por la base; no inventes."
        )
        return "Comparación basada en evidencia", text
    if name == "kb_cite":
        doc_id = _argument(arguments, "doc_id", True)
        text = (
            f"Documento: {doc_id}\n\n"
            "1. Usa la herramienta kb_cite o lee el recurso kb://documents/"
            f"{doc_id}.\n"
            "2. Devuelve título, URL, licencia, versión, fecha y sha256 tal cual; no completes datos ausentes.\n"
            "3. Si el documento no está indexado, dilo y sugiere latexkb search para encontrar el id correcto."
        )
        return "Cita con procedencia", text
    raise McpError(-32602, f"prompt desconocido: {name}")


def _get_prompt(name: str, arguments: dict) -> dict:
    if not isinstance(arguments, dict):
        raise McpError(-32602, "arguments debe ser un objeto")
    description, text = _prompt_text(name, arguments)
    return {
        "description": description,
        "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
    }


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
                "capabilities": {
                    "tools": {"listChanged": False},
                    "resources": {"subscribe": False, "listChanged": False},
                    "prompts": {"listChanged": False},
                },
                "serverInfo": {"name": "latex-kb", "version": cfg.version},
            },
        }
    if method in ("notifications/initialized", "notifications/cancelled"):
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOLS}}
    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"resources": RESOURCES}}
    if method == "resources/templates/list":
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {"resourceTemplates": RESOURCE_TEMPLATES},
        }
    if method == "resources/read":
        try:
            result = _read_resource(str(params.get("uri", "")))
        except McpError as exc:
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": exc.code, "message": str(exc)},
            }
        return {"jsonrpc": "2.0", "id": msg_id, "result": result}
    if method == "prompts/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"prompts": PROMPTS}}
    if method == "prompts/get":
        try:
            result = _get_prompt(str(params.get("name", "")), params.get("arguments") or {})
        except McpError as exc:
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": exc.code, "message": str(exc)},
            }
        return {"jsonrpc": "2.0", "id": msg_id, "result": result}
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
        response: dict | None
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
