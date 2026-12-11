---
name: seo-fix
description: Apply SEO fixes found by a Surfaceo audit — titles, meta descriptions, canonicals, image alt text, Open Graph, JSON-LD schema, lang and viewport — to WordPress (REST API + Surfaceo Connector plugin) or static HTML sites, with dry runs, diffs, backups and rollback. Use when the user says "fix it", "apply these", "update my meta tags/schema" or wants changes pushed to their site.
---

# Fix mode: audit → plan → approve → apply → verify

1. **Plan.** `plan_fixes()` (after `audit_site`) or `surfaceo fix plan --audit audit.json -o surfaceo-fixes.json`.
2. **Fill proposals.** For every `proposed: null`:
   - Title: 30–60 chars, primary query first, unique, brand at the end if it fits. Use GSC queries for the page if available.
   - Meta description: 110–155 chars, answers the intent, includes a reason to click.
   - Alt text: describe what the image shows, under 125 chars. Don't keyword-stuff. Purely decorative images get `alt=""`, so leave those out.
   - Schema: complete JSON-LD built only from confirmed facts (`generate_schema`).
   - OG: title, description, absolute image URL.
   Remove entries you can't fill confidently. Skipping beats guessing.
3. **Validate.** `surfaceo fix validate --plan surfaceo-fixes.json`. Errors must be zero.
4. **Show the user** a before → after table per URL and **get explicit approval**.
5. **Dry run, then apply:**
   - WordPress: needs the `surfaceo-connector` plugin (in `wordpress/surfaceo-connector`) plus `SURFACEO_WP_USER` / `SURFACEO_WP_APP_PASSWORD` (an Application Password, never the main password).
     `surfaceo fix apply --plan surfaceo-fixes.json --target wordpress --site https://site.com` (dry run), then add `--apply`.
   - Static/Git sites: `surfaceo fix apply --plan surfaceo-fixes.json --target static --root ./public` (writes a .diff), then `--apply`. Suggest committing on a branch and opening a PR.
6. **Report** what changed, the backup location, and the `manual` items (theme-level lang/viewport, unmatched URLs).
7. **Verify:** re-audit the changed URLs (`audit_page`). If anything broke: `surfaceo fix rollback --backup <path>`.

Never apply without approval, never overwrite an existing non-empty alt, and never put credentials in files or chat logs.
