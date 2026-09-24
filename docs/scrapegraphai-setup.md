# ScrapeGraphAI setup

Two ways to use ScrapeGraphAI here, depending on where you're running Claude:

## Option A: Claude Desktop (MCP server)

Wires ScrapeGraphAI's tools directly into Claude Desktop as an MCP server.

1. Get an API key from the ScrapeGraph dashboard.
2. Open Claude Desktop's config file:
   - macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
   - Windows: `%APPDATA%\Claude\claude_desktop_config.json`
3. Add:

   ```json
   {
     "mcpServers": {
       "scrapegraph-mcp": {
         "command": "npx",
         "args": [
           "mcp-remote@0.1.25",
           "https://mcp.scrapegraphai.com/mcp",
           "--header",
           "X-API-Key:YOUR_API_KEY"
         ]
       }
     }
   }
   ```

4. Restart Claude Desktop. Requires Node.js 18+ (for the `mcp-remote` proxy).

This only applies to Claude Desktop — Claude Code on the web/cloud sessions
don't read `claude_desktop_config.json`, and MCP connectors for a cloud
session are configured at claude.ai/customize/connectors, not by editing a
file mid-session.

## Option B: Direct API script (this repo)

`scripts/scrapegraphai_scrape.py` calls ScrapeGraphAI's `v2/scrape` REST
endpoint directly — no MCP layer needed. Useful for cloud sessions, CI, or
one-off comparisons against another scraper's output.

```bash
export SGAI_API_KEY="sgai-..."   # never commit this — env var only

# scrape specific URLs
python scripts/scrapegraphai_scrape.py https://example.com/thread/123

# or pull every URL out of a file (e.g. a list of pages another tool
# returned but couldn't open) and scrape all of them
python scripts/scrapegraphai_scrape.py --file references/discovery.md
```

Output lands in `out/scrapegraphai/<url-slug>.md`, one file per URL, plus a
stdout summary of which URLs returned a non-empty body. Use it to check
whether ScrapeGraphAI reaches content another scraper (e.g. Firecrawl)
couldn't: point both tools at the same URL list and diff the results.

Requires outbound access to `api.scrapegraphai.com`. In a sandboxed Claude
Code cloud session, that host must be added to the environment's network
allowlist (environment settings → Network access) before the script can
reach it.
