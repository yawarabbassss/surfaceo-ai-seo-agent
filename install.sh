#!/usr/bin/env bash
# Surfaceo installer for macOS/Linux. Creates an isolated venv and links the CLI + MCP server into ~/.local/bin.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON:-python3}"
command -v "$PY" >/dev/null || { echo "Python 3.10+ is required (https://www.python.org/downloads/)"; exit 1; }
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)' || { echo "Python 3.10+ is required"; exit 1; }

VENV="${SURFACEO_HOME:-$HOME/.surfaceo/venv}"
echo "→ Creating virtual environment at $VENV"
"$PY" -m venv "$VENV"
"$VENV/bin/python" -m pip install --quiet --upgrade pip
"$VENV/bin/python" -m pip install --quiet -e "$HERE[mcp]"

mkdir -p "$HOME/.local/bin"
ln -sf "$VENV/bin/surfaceo" "$HOME/.local/bin/surfaceo"
ln -sf "$VENV/bin/surfaceo-mcp" "$HOME/.local/bin/surfaceo-mcp"

echo "✓ Installed: $("$VENV/bin/surfaceo" --version)"
case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) echo "  Add to PATH: export PATH=\"\$HOME/.local/bin:\$PATH\"";; esac
cat <<'EOF'

Next:
  surfaceo audit https://example.com --summary
  Claude Code:  /plugin marketplace add yawarabbassss/surfaceo-ai-seo-agent  then  /plugin install surfaceo@surfaceo
  Other MCP clients: add {"command": "surfaceo-mcp"} — see docs/clients.md
Optional keys: PAGESPEED_API_KEY, OPENAI_API_KEY, PERPLEXITY_API_KEY, GEMINI_API_KEY, SURFACEO_WP_USER, SURFACEO_WP_APP_PASSWORD
EOF
