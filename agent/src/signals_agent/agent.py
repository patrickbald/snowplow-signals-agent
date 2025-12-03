# agent/src/signals_agent/agent.py

"""
Main agent orchestration agent.

DESIGN DECISION: Multi-agent coordination
This file coordinates multiple specialized agents:
1. Planning Agent - breaks down query
2. Action Agent - executes tasks
3. Validation Agent - checks completion
4. Answer Agent - synthesizes response

The agent manages state, tracks progress, and prevents infinite loops.
"""

import time
from typing import Dict, Any, List, Optional
from signals_agent.model import ClaudeModel
from signals_agent.tools import SignalsTools
from signals_agent.prompts import (
    get_planning_agent_prompt,
    get_action_agent_prompt,
    get_validation_agent_prompt,
    get_answer_agent_prompt,
    get_tool_descriptions,
    get_simple_agent_prompt,
)
from signals_agent.schemas import (
    QueryResult,
    Task,
    AgentState,
)
from signals_agent.signals_client import SignalsClient
from .user_resolver import UserResolver


class Agent:
    """
    Main Signals Agent orchestrator.
    
    DESIGN DECISION: Configuration
    - max_steps: Global safety limit (prevent infinite loops)
    - max_steps_per_task: Per-task limit
    - model: Which Claude model to use
    - use_multi_agent: Multi-agent vs single-agent mode
    """
    
    def __init__(
        self,
        max_steps: int = 20,
        max_steps_per_task: int = 5,
        model: str = "claude-sonnet-4-20250514",
        use_multi_agent: bool = True,
    ):
        """
        Initialize the agent.
        
        Args:
            max_steps: Maximum total steps across all tasks
            max_steps_per_task: Maximum steps per individual task
            model: Claude model to use
            use_multi_agent: Use multi-agent pattern vs single-agent
        """
        self.max_steps = max_steps
        self.max_steps_per_task = max_steps_per_task
        self.use_multi_agent = use_multi_agent
        
        # Initialize components
        self.model = ClaudeModel(model=model)
        self.client = SignalsClient()
        self.tools = SignalsTools(client=self.client)

        self.user_resolver = UserResolver(self.client)
        self._initialize_resolver()
        
        # Build tool schemas for Claude
        self.tool_schemas = self._build_tool_schemas()
        self.tools_dict = self._build_tools_dict()
        
        print(f"✅ Agent initialized (multi-agent={use_multi_agent})")

    def _initialize_resolver(self):
        """Initialize user resolver - discover available attribute keys."""
        try:
            # Try to discover from Signals API
            result = self.client.list_available_attributes()
            if result and hasattr(result, 'attribute_groups'):
                self.user_resolver.available_attribute_keys = list(set(
                    group.attribute_key 
                    for group in result.attribute_groups
                ))
            
            if not self.user_resolver.available_attribute_keys:
                self.user_resolver.available_attribute_keys = ['domain_userid']
                
            print(f"🔑 Attribute keys: {', '.join(self.user_resolver.available_attribute_keys)}")
            
        except Exception as e:
            print(f"⚠️  Could not discover attribute keys: {e}")
            self.user_resolver.available_attribute_keys = ['domain_userid']

    def _enhance_query_with_resolution(
        self, 
        query: str, 
        resolution: Optional[tuple[str, str]], 
        confidence: float
    ) -> str:
        """
        Enhance query with user resolution based on confidence.
        
        High confidence (>0.85): Use transparently
        Medium confidence (0.5-0.85): Suggest to Claude
        Low confidence (<0.5): No enhancement
        """
        if not resolution:
            return query
        
        attr_key, identifier = resolution
        
        if confidence > 0.85:
            enhanced = query
            pronouns_to_replace = [
                ('their', f'{identifier}\'s'),
                ('them', identifier),
                ('they', identifier),
                ('this user', f'user {identifier}'),
                ('that user', f'user {identifier}'),
                ('the user', f'user {identifier}'),
            ]
        
            for pronoun, replacement in pronouns_to_replace:
                enhanced = enhanced.replace(pronoun, replacement)
            
            return enhanced
        
        elif confidence > 0.5:
            # MEDIUM CONFIDENCE: Suggest to Claude
            return (
                f"The user is asking about {attr_key}: {identifier} "
                f"(referenced from previous conversation context).\n\n"
                f"User question: {query}"
            )
        
        else:
            # LOW CONFIDENCE: No enhancement
            return query
    
    
    def _build_tool_schemas(self) -> List[Dict[str, Any]]:
        """
        Build tool schemas for Claude API.
        
        DESIGN DECISION: Schema generation
        - Defines what tools Claude can call
        - Includes parameter types and descriptions
        - Must match tool function signatures
        """
        return [
            self.model.create_tool_schema(
                name="get_user_cart_value",
                description="Get the current cart value for a specific user",
                parameters={
                    "type": "object",
                    "properties": {
                        "user_id": {
                            "type": "string",
                            "description": "User identifier (domain_userid)"
                        }
                    },
                    "required": ["user_id"]
                }
            ),
            self.model.create_tool_schema(
                name="get_user_product_views",
                description="Get the product view count for a specific user",
                parameters={
                    "type": "object",
                    "properties": {
                        "user_id": {
                            "type": "string",
                            "description": "User identifier (domain_userid)"
                        }
                    },
                    "required": ["user_id"]
                }
            ),
            self.model.create_tool_schema(
                name="get_user_cart_additions",
                description="Get the cart addition count for a specific user",
                parameters={
                    "type": "object",
                    "properties": {
                        "user_id": {
                            "type": "string",
                            "description": "User identifier (domain_userid)"
                        }
                    },
                    "required": ["user_id"]
                }
            ),
            self.model.create_tool_schema(
                name="get_all_user_data",
                description="Get all available attributes for a specific user",
                parameters={
                    "type": "object",
                    "properties": {
                        "user_id": {
                            "type": "string",
                            "description": "User identifier (domain_userid)"
                        }
                    },
                    "required": ["user_id"]
                }
            ),
            self.model.create_tool_schema(
                name="analyze_user_behavior",
                description="Perform comprehensive behavioral analysis for a user",
                parameters={
                    "type": "object",
                    "properties": {
                        "user_id": {
                            "type": "string",
                            "description": "User identifier (domain_userid)"
                        }
                    },
                    "required": ["user_id"]
                }
            ),
            self.model.create_tool_schema(
                name="compare_users",
                description="Compare attributes across multiple users",
                parameters={
                    "type": "object",
                    "properties": {
                        "user_ids": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of user identifiers to compare"
                        },
                        "attributes": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of attribute names to compare"
                        }
                    },
                    "required": ["user_ids", "attributes"]
                }
            ),
            self.model.create_tool_schema(
                name="list_available_attributes",
                description="List all available attributes that can be queried",
                parameters={
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            ),
        ]
    
    
    def _build_tools_dict(self) -> Dict[str, Any]:
        """
        Build dictionary mapping tool names to functions.
        
        DESIGN DECISION: Dynamic tool mapping
        - Maps string names to actual functions
        - Used by model.execute_tool_loop()
        - Easy to add/remove tools
        """
        return {
            "get_user_cart_value": self.tools.get_user_cart_value,
            "get_user_product_views": self.tools.get_user_product_views,
            "get_user_cart_additions": self.tools.get_user_cart_additions,
            "get_all_user_data": self.tools.get_all_user_data,
            "analyze_user_behavior": self.tools.analyze_user_behavior,
            "compare_users": self.tools.compare_users,
            "list_available_attributes": self.tools.list_available_attributes,
        }
    
    
    def run(self, query: str) -> QueryResult:
        """
        Execute a query using the agent.
        
        This is the MAIN ENTRY POINT for the agent.
        
        DESIGN DECISION: Simple interface
        - User provides query string
        - Agent handles all complexity
        - Returns structured result
        
        Args:
            query: User's question
            
        Returns:
            QueryResult with answer and metadata
            
        Example:
            >>> agent = Agent()
            >>> result = agent.run("What is user abc123's cart value?")
            >>> print(result.answer)
            "User abc123 has $299.99 in their cart."
        """
        start_time = time.time()
        
        try:
            resolution, confidence = self.user_resolver.resolve_with_confidence(query)
            if resolution:
                print(f"Resolved {resolution[0]}:{resolution[1]} with confidence: {confidence:.2f}")
            else:
                print(f"No resolution, confidence: {confidence:.2f}")

            enhanced_query = self._enhance_query_with_resolution(query, resolution, confidence)

            if self.use_multi_agent:
                answer, tool_calls = self._run_multi_agent(enhanced_query)
            else:
                answer, tool_calls = self._run_single_agent(enhanced_query)

            if resolution and confidence > 0.5:
                self.user_resolver.register_user(resolution[0], resolution[1])
            
            execution_time = time.time() - start_time
            
            # Extract tool names used
            tools_used = list(set(call.get("tool", "") for call in tool_calls))
            
            return QueryResult(
                query=query,
                answer=answer,
                tasks_completed=len(tool_calls),
                tools_used=tools_used,
                execution_time_seconds=execution_time,
                success=True,
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            
            return QueryResult(
                query=query,
                answer=f"I encountered an error: {str(e)}",
                tasks_completed=0,
                tools_used=[],
                execution_time_seconds=execution_time,
                success=False,
            )
    
    
    def _run_single_agent(self, query: str) -> tuple[str, List[Dict[str, Any]]]:
        """
        Run in simple single-agent mode.
        
        DESIGN DECISION: Simplicity
        - One prompt, one agent
        - Faster for simple queries
        - Less overhead
        
        Args:
            query: User's question
            
        Returns:
            Tuple of (answer, tool_call_history)
        """
        # Get tool descriptions
        tool_desc = get_tool_descriptions(self.tools_dict)
        
        # Get system prompt
        system = get_simple_agent_prompt(tool_desc)
        
        # Execute tool loop
        answer, history = self.model.execute_tool_loop(
            initial_message=query,
            system=system,
            tools_dict=self.tools_dict,
            tool_schemas=self.tool_schemas,
            max_iterations=self.max_steps,
        )
        
        return answer, history
    
    
    def _run_multi_agent(self, query: str) -> tuple[str, List[Dict[str, Any]]]:
        """
        Run in multi-agent mode.
        
        DESIGN DECISION: For now, simplified
        - Full multi-agent is complex
        - Start with single-agent using action prompt
        - Can expand to true multi-agent later
        
        This is a TODO for full implementation.
        
        Args:
            query: User's question
            
        Returns:
            Tuple of (answer, tool_call_history)
        """
        # TODO: Implement full multi-agent pattern with:
        # 1. Planning Agent - create task list
        # 2. For each task:
        #    a. Action Agent - execute task
        #    b. Validation Agent - verify completion
        # 3. Answer Agent - synthesize final response
        
        # For now, use action agent prompt
        tool_desc = get_tool_descriptions(self.tools_dict)
        system = get_action_agent_prompt(tool_desc)
        
        answer, history = self.model.execute_tool_loop(
            initial_message=query,
            system=system,
            tools_dict=self.tools_dict,
            tool_schemas=self.tool_schemas,
            max_iterations=self.max_steps,
        )
        
        return answer, history
    
    
    def test_connection(self) -> bool:
        """
        Test if Signals API connection is working.
        
        Returns:
            True if connection successful
        """
        try:
            return self.client.test_connection()
        except Exception as e:
            print(f"❌ Connection test failed: {e}")
            return False
    
    
    def list_available_attributes(self):
        """
        Get list of available attributes.
        
        Returns:
            AvailableAttributes object
        """
        return self.client.list_available_attributes()


# ============================================================================
# USAGE EXAMPLES
# ============================================================================
"""
Example 1: Simple query
-----------------------
agent = Agent()
result = agent.run("What is user abc123's cart value?")
print(result.answer)
print(f"Took {result.execution_time_seconds:.2f} seconds")


Example 2: Complex query
------------------------
agent = Agent()
result = agent.run("Compare users abc123 and def456")
print(result.answer)
print(f"Used tools: {result.tools_used}")


Example 3: Test connection
--------------------------
agent = Agent()
if agent.test_connection():
    print("Ready to query!")
else:
    print("Check your credentials")
"""