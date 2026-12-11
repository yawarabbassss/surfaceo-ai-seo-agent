=== Surfaceo Connector ===
Contributors: yawarabbas
Tags: seo, schema, ai search, geo, rest api
Requires at least: 6.0
Tested up to: 6.7
Requires PHP: 7.4
Stable tag: 1.0.0
License: MIT

Lets the Surfaceo AI SEO agent write SEO titles, meta descriptions, canonicals, Open Graph and JSON-LD via the WordPress REST API.

== Description ==

Surfaceo is an open-source AI SEO, GEO and AEO agent. This connector exposes five post meta fields to authenticated REST requests:

* _surfaceo_title, _surfaceo_description, _surfaceo_canonical — synced into Yoast SEO or Rank Math when either is active, otherwise printed in the page head.
* _surfaceo_og — Open Graph tags (printed only when no SEO plugin is active).
* _surfaceo_schema — JSON-LD blocks, validated as JSON before saving and always printed.

Only users who can edit a post can write its fields. Nothing is sent anywhere — the plugin makes no outbound requests.

== Installation ==

1. Upload the `surfaceo-connector` folder to /wp-content/plugins/ (or zip it and use Plugins → Add New → Upload).
2. Activate it.
3. Create an Application Password under Users → Profile and give it to Surfaceo as SURFACEO_WP_USER / SURFACEO_WP_APP_PASSWORD.
