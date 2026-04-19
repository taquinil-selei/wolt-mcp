# wolt-mcp

A [Model Context Protocol](https://modelcontextprotocol.io) server that lets LLM agents (Claude Desktop, Cursor, custom Anthropic SDK apps, etc.) browse Wolt's restaurant catalogue, fetch menus and prices, and prepare carts for the user to confirm in the Wolt app.

> **Disclaimer.** This project uses Wolt's public unofficial endpoints for educational and personal use. It does **not** automate orders or payments. Use at your own risk. Not affiliated with Wolt Enterprises Oy.

## Status

Phase 1 (read-only) — alpha. See [Roadmap](#roadmap).

## Tools

| Tool | Description |
|---|---|
| `set_location` | Set the delivery location for the current session (lat/lon, optional label). |
| `search_venues` | Search venues near the session location with filters (cuisine, max delivery time, min rating, open now). |
| `get_venue` | Fetch venue details by slug. |
| `get_menu` | Fetch the full menu (categories + items + prices) for a venue. |
| `search_items` | Search individual menu items across venues (e.g. "cheapest pad thai under 40 min"). |
| `recommend_top` | Return the top N venues matching user criteria, ranked by a weighted score. |

## Install

Requires Python 3.11+.

```bash
git clone https://github.com/taquinil-selei/wolt-mcp.git
cd wolt-mcp
pip install -e .
```

Or with [uv](https://docs.astral.sh/uv/):

```bash
uv pip install -e .
```

## Run

```bash
wolt-mcp
```

The server speaks MCP over stdio.

## Configure in Claude Desktop

Add to `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS) or `%APPDATA%\Claude\claude_desktop_config.json` (Windows):

```json
{
  "mcpServers": {
    "wolt": {
      "command": "wolt-mcp",
      "env": {
        "WOLT_DEFAULT_LAT": "50.0755",
        "WOLT_DEFAULT_LON": "14.4378",
        "WOLT_DEFAULT_LANGUAGE": "cs"
      }
    }
  }
}
```

## Configure in Cursor

`~/.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "wolt": { "command": "wolt-mcp" }
  }
}
```

## Example session

```
You: Find me an Asian place under 40 minutes, rating 4.3+.
Claude: (calls set_location → recommend_top with cuisine="asian", max_delivery_min=40, min_rating=4.3)
        I found 3 options near you:
        1. SaSaZu — 4.6, 25 min, $$
        2. Wok in the Box — 4.4, 32 min, $
        3. Banh-mi-ba — 4.5, 38 min, $
```

## Development

```bash
pip install -e ".[dev]"
ruff check .
mypy src
pytest
```

## Roadmap

- **Phase 1** (current): read-only search, menu, ranking.
- **Phase 2**: cart preparation (`build_cart`, `validate_delivery`, `get_checkout_url` deeplink).
- **Phase 3** (opt-in, risky): authenticated order placement and tracking.
- **Phase 4**: community-contributed regional support beyond CZ/EU.

## License

MIT — see [LICENSE](LICENSE).
