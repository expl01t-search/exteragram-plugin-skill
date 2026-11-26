#!/usr/bin/env sh
# Thin wrapper: python3 install.py <args>. Examples:
#   sh install.sh                                (Claude Code, Codex, ~/.agents)
#   sh install.sh --project ~/dev/my-plugin all  (rule files for every tool)
#   sh install.sh --list
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
if command -v python3 >/dev/null 2>&1; then py=python3; else py=python; fi
exec "$py" "$here/install.py" "$@"
