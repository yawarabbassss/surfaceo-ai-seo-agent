# Security

- Surfaceo never stores credentials. WordPress access uses Application Passwords read from environment variables, and AI engine keys are read from the environment too.
- Fix mode is a dry run by default. Applied changes are backed up under `.surfaceo/backups/` for rollback.
- The HTTP MCP server (`surfaceo-mcp --http`) exposes write tools. Run it behind authentication and never on a public URL without protection.
- The crawler respects robots.txt by default and identifies itself as `SurfaceoBot`.

Report vulnerabilities privately to yaawarabbass@gmail.com rather than in a public issue.
