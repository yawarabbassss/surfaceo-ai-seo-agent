# Using Surfaceo with GSC, GA4, Ahrefs, Semrush and other data tools

Surfaceo doesn't bundle or resell any data provider. It's **compatible** with them: add the provider's MCP server to your AI client next to Surfaceo, and the `search-data-insights` skill pipes their rows into Surfaceo's analysis (`search_data_opportunities` tool / `surfaceo insights`). Every provider also offers CSV exports, and those work with no MCP at all.

| Data | Recommended route | Surfaceo uses it for |
|---|---|---|
| Google Search Console | A GSC MCP server (community servers such as `mcp-search-console` or `search-console-mcp`), or the Performance → Export CSV | striking distance, CTR gaps, cannibalization, decay, question queries |
| Google Analytics 4 | A GA4 MCP server, or Explore → Export CSV | weak-engagement landing pages |
| Ahrefs | Official remote MCP server (needs a paid Ahrefs plan), or Organic keywords export | competitor keyword gaps, backlink context |
| Semrush | Official remote MCP server (`https://mcp.semrush.com/v1/mcp`, uses API units), or Organic Research export | competitor keyword gaps |
| SE Ranking / DataForSEO / Serpstat | Their MCP servers or exports | keyword gaps, SERP and local rank data |
| PageSpeed Insights / CrUX | Built in (`surfaceo perf`, optional `PAGESPEED_API_KEY`) | Core Web Vitals |
| Bing Webmaster Tools | Export CSV (same columns as GSC) | ChatGPT search and Copilot visibility via Bing |

> Provider endpoints, plans and limits change. Check each provider's current docs before connecting.

## Claude Code example (`.mcp.json` in your project)

```json
{
  "mcpServers": {
    "surfaceo": { "command": "surfaceo-mcp" },
    "semrush":  { "type": "http", "url": "https://mcp.semrush.com/v1/mcp" },
    "gsc":      { "command": "npx", "args": ["-y", "search-console-mcp"] }
  }
}
```

Then ask: *"Pull the last 28 days of GSC query+page data for example.com, and the 28 days before, then run Surfaceo search data opportunities and give me the top 10 actions."*

## Export column names Surfaceo understands

Matching is case-insensitive and tolerant: `Top queries / Query / Keyword`, `Top pages / Page / Landing page / URL / Address`, `Clicks`, `Impressions`, `CTR` (with or without %), `Position / Average position / Current position`, `Sessions`, `Engagement rate`, `Key events / Conversions`, `Volume / Search volume`, `KD / Keyword difficulty`. GSC API rows (`{"keys": [...]}`) are supported through `gsc_dimensions`.
