# AGENTS.md (OpenCode)

Usa `SKILL.md` como router y `references/INDEX.md` como mapa. Con shell:

```bash
python3 tools/kb.py search "beamer overlays" --json
python3 tools/kb.py get beamer --section "overlay"
python3 tools/kb.py cite beamer
```

Reglas: máximo dos skills cargadas, procedencia obligatoria, nada de paquetes
o comandos inventados, y ejemplos completos que compilen.
