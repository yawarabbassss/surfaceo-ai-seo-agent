# Use Surfaceo in Claude, ChatGPT, Cursor, Gemini CLI, Codex and more

Surfaceo has three layers, so it works anywhere:

1. **Engine:** the `surfaceo` Python package and CLI (all measuring happens here).
2. **MCP server:** `surfaceo-mcp` exposes the engine as 15 tools to any MCP client.
3. **Skills:** expert playbooks (`skills/*/SKILL.md`) that teach the model how to use the tools well.

Install the engine once: `pip install "surfaceo[mcp]"` (or from this repo: `pip install -e ".[mcp]"`).

## Claude Code (full experience: skills + commands + agents + MCP)
```
/plugin marketplace add yawarabbassss/surfaceo-ai-seo-agent
/plugin install surfaceo@surfaceo
/surfaceo:setup
```
Then: `/surfaceo:audit https://example.com`

## Claude Desktop / claude.ai
- MCP: add to `claude_desktop_config.json` → `{"mcpServers": {"surfaceo": {"command": "surfaceo-mcp"}}}`.
- Skills: zip any `skills/<name>` folder and upload it under Settings → Capabilities → Skills (where your plan supports skills).

## ChatGPT
ChatGPT connects to **remote** MCP servers over HTTPS. This is available in developer mode or as custom connectors, depending on your plan and workspace settings.
1. Run `surfaceo-mcp --http --port 8765` on a machine you control.
2. Expose it over HTTPS (for example a Cloudflare Tunnel or ngrok, or deploy it behind your own domain with auth).
3. Add the URL (`https://<your-host>/mcp`) as a connector in ChatGPT.
4. Paste `docs/chatgpt-instructions.md` into a Custom GPT or project instructions to give ChatGPT the skills' playbook.

Security: the HTTP server has write tools (`apply_fixes`). Only expose it behind authentication, and leave `SURFACEO_WP_*` unset on public deployments unless you need fixes.

## Cursor / Windsurf / VS Code
Add to the MCP config (`.cursor/mcp.json` etc.): `{"mcpServers": {"surfaceo": {"command": "surfaceo-mcp"}}}`.

## Gemini CLI
In `~/.gemini/settings.json`: `{"mcpServers": {"surfaceo": {"command": "surfaceo-mcp"}}}`.

## OpenAI Codex CLI and other agents
Add `surfaceo-mcp` as an MCP server per the client's docs. `AGENTS.md` at the repo root gives coding agents the same rules as the skills.

## No MCP at all
Any agent that can run shell commands can use the CLI: `surfaceo audit <url> --summary` prints compact JSON.
