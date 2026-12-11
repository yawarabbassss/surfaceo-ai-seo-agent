# WordPress fix mode

1. Zip `wordpress/surfaceo-connector` and upload it under **Plugins → Add New → Upload Plugin**, then activate it.
   - With **Yoast SEO** or **Rank Math** active, Surfaceo writes into their title/description/canonical fields, so their UI stays the source of truth.
   - With neither, the connector prints the meta description, canonical and Open Graph itself.
   - JSON-LD is always added as an extra block (safe alongside Yoast/Rank Math graphs).
2. **Users → Profile → Application Passwords** → create one named "Surfaceo".
3. Set the credentials in your shell (never in a file you commit):
   ```bash
   export SURFACEO_WP_USER="your-username"
   export SURFACEO_WP_APP_PASSWORD="xxxx xxxx xxxx xxxx xxxx xxxx"
   ```
   PowerShell: `$env:SURFACEO_WP_USER="..."; $env:SURFACEO_WP_APP_PASSWORD="..."`
4. Run:
   ```bash
   surfaceo audit https://site.com -o audit.json
   surfaceo fix plan --audit audit.json          # then fill the proposals (your AI agent does this)
   surfaceo fix validate
   surfaceo fix apply --target wordpress --site https://site.com           # dry run
   surfaceo fix apply --target wordpress --site https://site.com --apply   # write
   surfaceo fix rollback --backup .surfaceo/backups/wp-<timestamp>.json    # undo
   ```
Image alt text is fixed in both the Media Library and the `<img>` tags inside post content (existing non-empty alts are never overwritten). Theme-level items (html lang, viewport) are reported as manual steps.

Use a staging site first if you have one. Hosting firewalls (e.g. Wordfence, some managed hosts) can block REST writes. Allow the Application Password user if requests return 401/403.
