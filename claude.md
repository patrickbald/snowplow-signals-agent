# Snowplow Signals Agent

An AI agent that queries Snowplow Signals for real-time behavioral analytics using natural language.

## Tech Stack

- **Language:** Python 3.11+
- **Package Manager:** uv
- **LLM:** Claude (Anthropic API)
- **Data Source:** Snowplow Signals API
- **Validation:** Pydantic v2
- **CLI Formatting:** Rich

## Project Structure

```
agent/                          # Main Python package
├── src/signals_agent/
│   ├── agent.py                # Main orchestration (Agent class)
│   ├── model.py                # Claude API interface (ClaudeModel)
│   ├── tools.py                # 8 query tools (SignalsTools)
│   ├── signals_client.py       # Signals SDK wrapper
│   ├── user_resolver.py        # User ID/pronoun resolution
│   ├── prompts.py              # System prompts
│   ├── schemas.py              # Pydantic models
│   └── cli.py                  # CLI entry point
├── src/tests/                  # Test files
├── pyproject.toml
└── .env                        # API credentials (git-ignored)

signals-config/                 # Signals attribute docs
docs/                           # Documentation
```

## Key Commands

```bash
# Install dependencies
cd agent && uv sync

# Run agent interactively
uv run signals-agent

# Run single query
uv run signals-agent "What is user abc123's cart value?"

# Run tests
uv run python src/tests/test_signals_connection.py  # Test Signals API
uv run python src/tests/test_all_tools.py           # Test all tools
uv run python src/tests/test_agent_simple.py        # End-to-end tests
```

## Environment Variables

Required in `agent/.env`:
```bash
ANTHROPIC_API_KEY=sk-ant-...
SNOWPLOW_SIGNALS_API_URL=https://signals.snowplowanalytics.com
SNOWPLOW_SIGNALS_API_KEY=...
SNOWPLOW_SIGNALS_API_KEY_ID=...
SNOWPLOW_SIGNALS_ORG_ID=...
```

## Code Conventions

- Type hints on all functions
- Pydantic models for structured data, dicts for tool returns (LLM-friendly)
- Docstrings for public methods
- Tools return dicts for easy Claude processing
- Auto-discovery of Signals attributes (no hardcoded lists)

## Adding New Tools

1. Add tool method to `tools.py` with docstring
2. Add tool schema to `agent.py` in `_build_tool_schemas()`
3. Add to `tools_dict` in `_build_tools_dict()`
4. Write test in `test_all_tools.py`

## Available Tools

1. `get_user_cart_value` - Cart value for user
2. `get_user_product_views` - Product view count
3. `get_user_cart_additions` - Add-to-cart count
4. `get_all_user_data` - All attributes for user
5. `analyze_user_behavior` - Behavioral analysis with insights
6. `compare_users` - Compare attributes across users
7. `list_available_attributes` - Discover available attributes
8. `get_user_attributes` - Query specific attributes

## Test User ID

`55e7235f-c575-4f1e-95d8-4e03c983f9f5` - Has cart value, product views, cart additions

## Current Limitations

- Single user queries only (no aggregation across users)
- Requires explicit user IDs (or pronoun resolution after first mention)
- No time-based filtering
- No warehouse access (Signals API only)
