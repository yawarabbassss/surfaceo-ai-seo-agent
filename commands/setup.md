---
description: Install or update the Surfaceo engine and check the MCP server
argument-hint: ''
allowed-tools: Bash
---

Install Surfaceo for this plugin: run `pip install -e "${CLAUDE_PLUGIN_ROOT}[mcp]"` (use `python -m pip`, or `py -m pip` on Windows, if `pip` is missing; add `--break-system-packages` only if pip refuses because of an externally managed environment). Then run `surfaceo --version` and `surfaceo-mcp --version`. If Python 3.10+ is missing, tell the user how to install it for their OS. Finally show optional keys: PAGESPEED_API_KEY, OPENAI_API_KEY, PERPLEXITY_API_KEY, GEMINI_API_KEY, SURFACEO_WP_USER/SURFACEO_WP_APP_PASSWORD, and remind them to restart Claude Code so the MCP server loads.
