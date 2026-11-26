#!/usr/bin/env sh
set -eu
target="${1:-all}"
here="$(cd "$(dirname "$0")" && pwd)"
src="$here/skills/exteragram-plugin"
[ -f "$src/SKILL.md" ] || { echo "SKILL.md not found in $src" >&2; exit 1; }

install_to() {
  name="$1"; dir="$2"
  mkdir -p "$dir"
  rm -rf "$dir/exteragram-plugin"
  cp -R "$src" "$dir/exteragram-plugin"
  echo "installed for $name -> $dir/exteragram-plugin"
}

case "$target" in
  claude) install_to claude "$HOME/.claude/skills" ;;
  codex)  install_to codex "${CODEX_HOME:-$HOME/.codex}/skills" ;;
  agents) install_to agents "$HOME/.agents/skills" ;;
  all)
    install_to claude "$HOME/.claude/skills"
    install_to codex "${CODEX_HOME:-$HOME/.codex}/skills"
    install_to agents "$HOME/.agents/skills"
    ;;
  *) echo "usage: install.sh [all|claude|codex|agents]" >&2; exit 2 ;;
esac
