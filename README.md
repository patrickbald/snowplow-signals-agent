# Snowplow Signals Agent

An AI agent that queries Snowplow Signals for real-time behavioral analytics insights.

## Overview

This agent connects to Snowplow Signals to answer questions about user behavior in real-time. It's designed to work with any Snowplow implementation, with example integration against the [signals-ecommerce-demo](https://github.com/patrickbald/signals-ecommerce-demo-pb).

## Architecture
```
User → Demo Store → Snowplow Pipeline → Snowflake + Signals
                                              ↓
                                    Agent (queries via API)
```

## Project Structure
```
agent/                  # Python CLI agent
├── src/
│   └── signals_agent/
│       ├── agent.py           # Main orchestration
│       ├── model.py           # LLM interface
│       ├── tools.py           # Signals API tools
│       ├── prompts.py         # System prompts
│       ├── schemas.py         # Pydantic models
│       ├── signals_client.py  # Signals SDK wrapper
│       └── cli.py             # CLI entry point
├── pyproject.toml
└── .env

signals-config/         # Signals attribute documentation
└── attributes_reference.md

docs/                   # Documentation
├── SETUP.md
├── ATTRIBUTES.md
└── AGENT_USAGE.md
```

## Prerequisites

- Python 3.10+
- [uv](https://github.com/astral-sh/uv) package manager
- Anthropic API key (for Claude)
- Snowplow Signals API credentials
- (Optional) [signals-ecommerce-demo](https://github.com/patrickbald/signals-ecommerce-demo-pb) running to generate events

## Setup

### 1. Install Dependencies
```bash
cd agent
uv sync
```

### 2. Configure Environment

Create `agent/.env`:
```bash
# Anthropic API Key
ANTHROPIC_API_KEY=your_anthropic_key

# Snowplow Signals API
SNOWPLOW_SIGNALS_API_URL=your_signals_api_url
SNOWPLOW_SIGNALS_API_KEY=your_api_key
SNOWPLOW_SIGNALS_API_KEY_ID=your_api_key_id
SNOWPLOW_SIGNALS_ORG_ID=your_org_id
```

### 3. Run the Agent
```bash
uv run signals-agent
```

## Usage with Demo Store

To generate events for the agent to query:

1. **Clone and run the demo store** (separate repo):
```bash
   git clone https://github.com/patrickbald/signals-ecommerce-demo-pb.git
   cd signals-ecommerce-demo-pb/frontend
   npm install && npm start
```

2. **Interact with the demo** to generate events
   - View products
   - Add items to cart
   - Trigger interventions

3. **Query with the agent**:
```bash
   cd snowplow-signals-agent/agent
   uv run signals-agent
```

## Example Queries

Once the agent is running, you can ask:

- "How many products has the user viewed in the last session?"
- "What is the current cart value for user X?"
- "Show me users who have added items to cart but not purchased"
- "Which products are being viewed most today?"

## Documentation

- [Setup Guide](docs/SETUP.md) - Detailed setup instructions
- [Attributes Reference](docs/ATTRIBUTES.md) - Available Signals attributes
- [Agent Usage](docs/AGENT_USAGE.md) - CLI usage and examples

## Development

This agent follows the design patterns from [Dexter](https://github.com/virattt/dexter):

- **Multi-agent architecture**: Planning, Action, Validation, Answer agents
- **Tool-based execution**: Modular tools for Signals API queries
- **Self-validation**: Checks work and iterates until complete
- **Safety features**: Loop detection and step limits

## Architecture for Enterprise

The agent is designed to be extensible for enterprise multi-agent systems:

- Modular tool system for easy integration
- Type-safe schemas for reliability  
- Configurable LLM backend
- Structured output for downstream processing

## License

MIT
