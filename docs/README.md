# Documentación híbrida

Este proyecto separa el conocimiento **público** de la operación **interna**
con dos submódulos git:

```text
docs/
├── public/    # submódulo público  → enerBydev/latex-Super-Skills-docs
└── internal/  # submódulo privado → enerBydev/latex-Super-Skills-docs-internal
```

## Por qué

- Lo público (arquitectura, guías, referencia) se comparte y se revisa abierto.
- Lo interno (ADRs, runbooks, métricas, seguridad, devlog) requiere acceso
  privado.
- Ningún contenido se duplica: cada documento tiene un solo hogar.

## Inicializar

```bash
git clone --recurse-submodules git@github.com:enerBydev/latex-Super-Skills.git
# o, en un clon existente:
git submodule update --init --recursive
```

Si el submódulo interno falla por autenticación, configura tu clave SSH en
GitHub o usa `git config submodule.docs/internal.url <url-https-con-token>`.

## Actualizar

Los submódulos se fijan por **commit**, no por rama:

```bash
cd docs/public && git pull && cd ../..
git add docs/public
git commit -m "docs: bump public documentation"
```

Haz lo mismo con `docs/internal` cuando cambie.

## Regla de oro

Antes de escribir: ¿esto puede verlo cualquiera (público) o describe
operación/decisiones internas (interno)? En caso de duda, interno.
