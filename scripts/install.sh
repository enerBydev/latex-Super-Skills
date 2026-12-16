#!/usr/bin/env bash
# Instala latex-Super-Skills en los agentes soportados.
# Idempotente: no duplica enlaces y hace backup de lo que reemplaza.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
SKILL_NAME="latex-super-skills"
PACK_REL=".local/share/latex-super-skills"
TARGET=""
DEST="${HOME}"
LIST=0

usage() {
  cat <<'EOF'
Uso: install.sh --target <claude|opencode|codex|gemini|cursor|copilot|all> [--dest DIR]
       install.sh --list

  --target T  agente destino (o 'all')
  --dest D    raíz donde instalar (por defecto: $HOME)
  --list      muestra los targets disponibles
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target) TARGET="${2:-}"; shift 2 ;;
    --target=*) TARGET="${1#*=}"; shift ;;
    --dest) DEST="${2:-}"; shift 2 ;;
    --dest=*) DEST="${1#*=}"; shift ;;
    --list) LIST=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "install.sh: opción desconocida: $1" >&2; exit 2 ;;
  esac
done

if [[ $LIST -eq 1 ]]; then
  echo "claude opencode codex gemini cursor copilot"
  exit 0
fi

if [[ -z "$TARGET" ]]; then
  echo "install.sh: falta --target (usa --list para ver opciones)" >&2
  exit 2
fi

mkdir -p "$DEST"
DEST="$(cd "$DEST" && pwd)"
SKILL_ROOT="$DEST/$PACK_REL"
HOME_DIR="${HOME:-}"
if [[ -n "$HOME_DIR" && -d "$HOME_DIR" ]]; then
  HOME_DIR="$(cd "$HOME_DIR" && pwd)"
fi

install_link() { # $1=etiqueta $2=ruta relativa
  local label="$1" rel="$2" dest
  dest="$DEST/$rel"
  mkdir -p "$(dirname "$dest")"
  if [[ -L "$dest" ]]; then
    local current
    current="$(readlink -f "$dest" || true)"
    if [[ "$current" == "$(readlink -f "$ROOT")" ]]; then
      echo "ok: $label ya apunta a $dest"
      return 0
    fi
  fi
  if [[ -e "$dest" || -L "$dest" ]]; then
    local backup
    backup="$dest.bak.$(date -u +%Y%m%dT%H%M%SZ)"
    mv "$dest" "$backup"
    echo "backup: $dest -> $backup"
  fi
  ln -s "$ROOT" "$dest"
  echo "linked: $label -> $dest"
}

install_pack() {
  install_link "pack ($SKILL_NAME)" "$PACK_REL"
}

render() { # $1=origen; sustituye {{SKILL_ROOT}} por la ruta absoluta del pack
  local escaped
  escaped="${SKILL_ROOT//\\/\\\\}"
  escaped="${escaped//&/\\&}"
  escaped="${escaped//|/\\|}"
  sed "s|{{SKILL_ROOT}}|$escaped|g" "$1"
}

install_file() { # $1=etiqueta $2=origen $3=ruta relativa
  local label="$1" src="$2" rel="$3" dest
  dest="$DEST/$rel"
  mkdir -p "$(dirname "$dest")"
  if [[ -f "$dest" ]] && render "$src" | cmp -s - "$dest"; then
    echo "ok: $label ya actualizado en $dest"
    return 0
  fi
  if [[ -e "$dest" ]]; then
    local backup
    backup="$dest.bak.$(date -u +%Y%m%dT%H%M%SZ)"
    cp "$dest" "$backup"
    echo "backup: $dest -> $backup"
  fi
  render "$src" > "$dest"
  echo "copied: $label -> $dest"
}

warn_workspace_scope() { # $1=target
  case "$1" in
    cursor|copilot)
      if [[ "$DEST" == "$HOME_DIR" ]]; then
        echo "aviso: $1 lee reglas a nivel de proyecto; con --dest \"$HOME\" el archivo probablemente no se lea fuera de un proyecto." >&2
        echo "       usa la raíz del proyecto: --dest /ruta/al/proyecto" >&2
      fi
      ;;
  esac
}

install_target() {
  case "$1" in
    claude|opencode|codex|gemini|cursor|copilot) ;;
    *) echo "install.sh: target desconocido: $1" >&2; return 2 ;;
  esac
  warn_workspace_scope "$1"
  install_pack
  case "$1" in
    claude) install_link claude ".claude/skills/$SKILL_NAME" ;;
    opencode) install_link opencode ".config/opencode/skills/$SKILL_NAME" ;;
    codex) install_file codex "$ROOT/adapters/AGENTS.md" ".codex/AGENTS.md" ;;
    gemini) install_file gemini "$ROOT/adapters/GEMINI.md" ".gemini/GEMINI.md" ;;
    cursor) install_file cursor "$ROOT/adapters/cursor/latex-super-skills.mdc" ".cursor/rules/latex-super-skills.mdc" ;;
    copilot) install_file copilot "$ROOT/adapters/copilot/copilot-instructions.md" ".github/copilot-instructions.md" ;;
  esac
}

if [[ "$TARGET" == "all" ]]; then
  for agent in claude opencode codex gemini cursor copilot; do
    install_target "$agent"
  done
else
  install_target "$TARGET"
fi

echo "Instalación completada en $DEST"
