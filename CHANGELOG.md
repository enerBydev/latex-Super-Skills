# Changelog

Todas las cambios notables de este proyecto se documentan aquí.
Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/);
versionado [SemVer](https://semver.org/lang/es/).

## [Unreleased]

## [0.1.0] - 2026-12-10

### Añadido

- Router `SKILL.md` y 6 skills de dominio: core, math, tables, bib, graphics, debug.
- 14 referencias destiladas con procedencia, licencia y fecha de verificación.
- `sources/registry.toml` con el catálogo curado de fuentes TeX/LaTeX.
- CLI `latexkb` (stdlib): validate, sync, index, search, get, cite, status,
  metrics, trace, doctor, audit, eval, report y pipeline.
- Servidor MCP stdio con herramientas `kb_search`, `kb_get`, `kb_status`, `kb_cite`.
- Pipeline de cinco pilares y workflows de CI y refresh.
- Adaptadores para Claude Code, OpenCode, Codex, Gemini CLI, Cursor y Copilot.
- Documentación híbrida en submódulos `docs/public` y `docs/internal`.
