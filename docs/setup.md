# Snowplow Signals Agent - Setup Guide

## Prerequisites

- Python 3.11 or higher
- [uv](https://github.com/astral-sh/uv) package manager
- Snowplow Signals account with API access
- Anthropic API key for Claude
- (Optional) Demo e-commerce store for generating test data

## Installation

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd snowplow-signals-agent/agent
```

### 2. Install Dependencies

Using uv:
```bash
uv sync
```

This will install:
- `anthropic>=0.18.0` - Claude API client
- `snowplow-signals>=0.4.0` - Signals SDK
- `pydantic>=2.0.0` - Data validation
- `python-dotenv>=1.0.0` - Environment variables
- `rich>=13.0.0` - CLI formatting

### 3. Configure Environment Variables

Create a `.env` file in the `agent/` directory:

```bash
# Snowplow Signals API Configuration
SNOWPLOW_SIGNALS_API_URL=https://signals.snowplowanalytics.com
SNOWPLOW_SIGNALS_API_KEY=your_api_key_here
SNOWPLOW_SIGNALS_API_KEY_ID=your_key_id_here
SNOWPLOW_SIGNALS_ORG_ID=your_org_id_here

# Anthropic API Configuration
ANTHROPIC_API_KEY=sk-ant-your_key_here
```

#### Getting Your Snowplow Signals Credentials

1. Log into your Snowplow BDP Console
2. Navigate to **Signals → API Keys**
3. Create a new API key or use existing
4. Copy the following values:
   - API Key
   - API Key ID
   - Organization ID
5. The API URL is typically `https://signals.snowplowanalytics.com`

#### Getting Your Anthropic API Key

1. Go to https://console.anthropic.com/
2. Sign up or log in
3. Navigate to **API Keys** section
4. Click **Create Key**
5. Copy the key (starts with `sk-ant-`)
6. Add to your `.env` file

### 4. Verify Installation

Test that everything is configured correctly:

```bash
# Test Signals connection
uv run python -c "from signals_agent.signals_client import SignalsClient; print(SignalsClient().test_connection())"

# Test available attributes
uv run python -c "from signals_agent.signals_client import SignalsClient; print(SignalsClient().list_available_attributes())"
```

Expected output:
```
✅ Signals client initialized successfully
✅ Successfully connected to Snowplow Signals API
```

## Demo Store Setup (Optional)

If you want to generate test data, set up the demo e-commerce store:

### 1. Clone Demo Store

```bash
cd ~/projects  # or your preferred location
git clone https://github.com/patrickbald/signals-ecommerce-demo-pb.git
cd signals-ecommerce-demo-pb
```

### 2. Install and Run

```bash
npm install
npm run dev
```

### 3. Generate Test Data

1. Open the demo store in your browser (usually `http://localhost:3000`)
2. Browse products (generates `product_view` events)
3. Add items to cart (generates `add_to_cart` events)
4. Check browser DevTools → Network tab to see Snowplow events firing
5. Note your `domain_userid` from the cookie or events

### 4. Wait for Processing

Events flow through: **Demo Store → Snowplow Pipeline → Snowflake → Signals**

- Initial processing can take 5-10 minutes
- Check Signals console to verify attributes are being computed

## Troubleshooting

### "Failed to connect to Signals API"

**Problem:** Invalid credentials or network issue

**Solutions:**
- Verify all credentials in `.env` are correct
- Check that API URL doesn't have trailing slash
- Ensure your IP isn't blocked (check Signals console)
- Try regenerating API key in Signals console

### "Attributes return None values"

**Problem:** Signals hasn't computed attributes yet or they're not deployed

**Solutions:**
- Check Signals console → Attributes section
- Verify attributes are **Active/Deployed** (not just defined)
- Wait 5-10 minutes for initial computation
- Generate more events in demo store
- Check Signals processing status

### "ImportError: No module named 'signals_agent'"

**Problem:** Package not installed or wrong directory

**Solutions:**
```bash
cd ~/projects/snowplow-signals-agent/agent
uv sync
```

### "TypeError: get_group_attributes() missing argument"

**Problem:** Outdated Signals SDK or incorrect method call

**Solutions:**
- Ensure you're using `snowplow-signals>=0.4.0`
- Use `get_user_attributes()` with specific attribute names
- Don't call SDK methods directly - use SignalsClient wrapper

## Next Steps

- Read [attributes.md](./attributes.md) to understand available Signals attributes
- Read [agent_usage.md](./agent_usage.md) to learn how to use the agent
- Run the agent: `uv run signals-agent`

## Project Structure

```
snowplow-signals-agent/
├── agent/
│   ├── src/
│   │   └── signals_agent/
│   │       ├── __init__.py
│   │       ├── schemas.py          # Data models
│   │       ├── signals_client.py   # API wrapper
│   │       ├── tools.py            # Query functions
│   │       ├── model.py            # LLM interface
│   │       ├── prompts.py          # System prompts
│   │       ├── agent.py            # Main orchestration
│   │       └── cli.py              # CLI interface
│   ├── pyproject.toml
│   └── .env                        # Your credentials (git ignored)
├── signals-config/
│   └── attributes_reference.md
└── docs/
    ├── setup.md                    # This file
    ├── attributes.md
    └── agent_usage.md
```

## Support

- **Snowplow Signals Docs:** https://docs.snowplow.io/docs/signals/
- **Anthropic API Docs:** https://docs.anthropic.com/
- **Project Issues:** <your-repo-issues-url>