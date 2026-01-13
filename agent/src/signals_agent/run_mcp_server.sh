#!/bin/bash
# Run the Signals MCP Server

cd "$(dirname "$0")"
uv run python -m signals_agent.mcp_server