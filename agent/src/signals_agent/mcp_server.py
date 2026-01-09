"""
MCP Server for Signals Agent

Exposes two tools:
1. discover_user_behavioral_attributes - Find relevant attributes for intent
2. query_user_behavioral_attributes - Fetch specific attribute values

This wraps the existing SignalsTools to provide agentic discovery.
"""

import asyncio
import json
from typing import Any, Dict, List, Optional
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from signals_agent.signals_client import SignalsClient
from signals_agent.tools import SignalsTools
from signals_agent.attribute_discovery import AttributeDiscovery


# Initialize components
signals_client = SignalsClient()
signals_tools = SignalsTools(client=signals_client)
attribute_discovery = AttributeDiscovery(client=signals_client)

# Create MCP server
server = Server("snowplow-signals-agent")


@server.list_tools()
async def list_tools() -> List[Tool]:
    """Define the two tools available to external agents."""
    return [
        Tool(
            name="discover_user_behavioral_attributes",
            description=(
                "Discover what behavioral attributes Snowplow Signals has for a user "
                "that are relevant to a specific intent or task. Returns attributes "
                "with confidence scores and suggested queries."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "user_identifier": {
                        "type": "string",
                        "description": "User identifier (domain_userid or other attribute key)"
                    },
                    "intent_context": {
                        "type": "string",
                        "description": "Natural language description of what you're trying to accomplish"
                    },
                    "missing_parameters": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of parameters you need to fill (e.g., ['origin', 'date'])"
                    }
                },
                "required": ["user_identifier", "intent_context"]
            }
        ),
        Tool(
            name="query_user_behavioral_attributes",
            description=(
                "Retrieve specific behavioral attribute values for a user. "
                "Use after discovery to get actual data."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "user_identifier": {
                        "type": "string",
                        "description": "User identifier (domain_userid or other attribute key)"
                    },
                    "attributes": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of attribute names to retrieve"
                    }
                },
                "required": ["user_identifier", "attributes"]
            }
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: Any) -> List[TextContent]:
    """Handle tool calls from external agents."""
    
    if name == "discover_user_behavioral_attributes":
        return await handle_discovery(arguments)
    
    elif name == "query_user_behavioral_attributes":
        return await handle_query(arguments)
    
    else:
        return [TextContent(
            type="text",
            text=json.dumps({"error": f"Unknown tool: {name}"})
        )]


async def handle_discovery(args: Dict[str, Any]) -> List[TextContent]:
    """
    Handle attribute discovery requests.
    
    This is the "smart" part - figure out which of our 8 tools
    are relevant to the tracking agent's intent.
    """
    user_id = args["user_identifier"]
    intent_context = args["intent_context"]
    missing_params = args.get("missing_parameters", [])
    
    try:
        # Use attribute discovery logic
        relevant_attrs = await attribute_discovery.discover_relevant_attributes(
            user_id=user_id,
            intent_context=intent_context,
            missing_parameters=missing_params
        )
        
        result = {
            "available_attributes": relevant_attrs,
            "suggested_queries": attribute_discovery.generate_query_suggestions(
                relevant_attrs,
                missing_params
            )
        }
        
        return [TextContent(
            type="text",
            text=json.dumps(result)
        )]
        
    except Exception as e:
        return [TextContent(
            type="text",
            text=json.dumps({"error": str(e)})
        )]


async def handle_query(args: Dict[str, Any]) -> List[TextContent]:
    """
    Handle attribute query requests.
    
    Routes to appropriate tools from our existing 8 tools.
    """
    user_id = args["user_identifier"]
    attributes = args["attributes"]
    
    try:
        # Use existing tools to fetch data
        result = signals_tools.get_user_attributes(
            user_id=user_id,
            attributes=attributes
        )
        
        # Add cache hit indicator (could track this)
        result["_cache_hit"] = False  # TODO: Implement caching
        
        return [TextContent(
            type="text",
            text=json.dumps(result)
        )]
        
    except Exception as e:
        return [TextContent(
            type="text",
            text=json.dumps({"error": str(e)})
        )]


async def main():
    """Run the MCP server."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())