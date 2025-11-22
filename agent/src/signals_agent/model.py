# agent/src/signals_agent/model.py

"""
Interface to Anthropic's Claude API.

DESIGN DECISION: Why wrap the Anthropic SDK?
1. Abstraction: Agent doesn't need to know API details
2. Consistency: Standard interface for all LLM interactions
3. Tool handling: Manages function calling/tool use
4. Context management: Tracks conversation history
5. Testing: Easy to mock for tests

"""

import os
from typing import List, Dict, Any, Optional, Callable
from anthropic import Anthropic
from anthropic.types import Message, ContentBlock, TextBlock, ToolUseBlock
from dotenv import load_dotenv

load_dotenv()


class ClaudeModel:
    """
    Interface to Claude API with tool/function calling support.
    
    DESIGN DECISION: Conversation as list of messages
    - Claude API uses messages format (like ChatGPT)
    - Each message has role (user/assistant) and content
    - Tools are provided in each API call
    - Tool results sent as new messages
    
    This is different from completion APIs - it's conversational.
    """
    
    def __init__(
        self,
        model: str = "claude-sonnet-4-20250514",
        api_key: Optional[str] = None,
        max_tokens: int = 4096,
    ):
        """
        Initialize Claude model interface.
        
        DESIGN DECISION: Model selection
        - Default: claude-sonnet-4-20250514 (Sonnet 4)
        - Fast, intelligent, good for tool use
        - Can override for opus (slower, smarter) or haiku (faster, cheaper)
        
        Args:
            model: Claude model identifier
            api_key: Anthropic API key (or use ANTHROPIC_API_KEY env var)
            max_tokens: Maximum tokens in response
        """
        self.model = model
        self.max_tokens = max_tokens
        
        # Initialize Anthropic client
        api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError(
                "Missing Anthropic API key. Set ANTHROPIC_API_KEY environment variable "
                "or pass api_key parameter."
            )
        
        self.client = Anthropic(api_key=api_key)
        
        print(f"✅ Claude model initialized: {model}")
    
    
    def send_message(
        self,
        messages: List[Dict[str, Any]],
        system: Optional[str] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: float = 0.7,
    ) -> Message:
        """
        Send message(s) to Claude and get response.
        
        DESIGN DECISION: Messages format
        Claude uses a messages array like:
        [
            {"role": "user", "content": "What is user abc123's cart value?"},
            {"role": "assistant", "content": "I'll check that for you..."},
            {"role": "user", "content": "Here are the tool results..."}
        ]
        
        This allows multi-turn conversations with tool use.
        
        Args:
            messages: List of message dicts with role and content
            system: System prompt (instructions for Claude)
            tools: Available tools Claude can call
            temperature: Randomness (0=deterministic, 1=creative)
            
        Returns:
            Message object from Claude API
            
        Example:
            >>> messages = [{"role": "user", "content": "What is 2+2?"}]
            >>> response = model.send_message(messages, system="You are a calculator")
            >>> print(response.content[0].text)
            "2 + 2 = 4"
        """
        try:
            # Call Claude API
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                temperature=temperature,
                system=system if system else None,
                messages=messages,
                tools=tools if tools else None,
            )
            
            return response
            
        except Exception as e:
            raise RuntimeError(f"Failed to get response from Claude: {e}")
    
    
    def extract_tool_calls(self, message: Message) -> List[Dict[str, Any]]:
        """
        Extract tool calls from Claude's response.
        
        DESIGN DECISION: Claude's tool use format
        When Claude wants to use a tool, the response contains:
        {
            "type": "tool_use",
            "id": "toolu_123",
            "name": "get_user_cart_value",
            "input": {"user_id": "abc123"}
        }
        
        We extract these and convert to our tool call format.
        
        Args:
            message: Response from Claude API
            
        Returns:
            List of tool call dicts
            
        Example:
            >>> tool_calls = model.extract_tool_calls(response)
            >>> for call in tool_calls:
            ...     print(f"Tool: {call['name']}, Input: {call['input']}")
            Tool: get_user_cart_value, Input: {'user_id': 'abc123'}
        """
        tool_calls = []
        
        for block in message.content:
            if isinstance(block, ToolUseBlock):
                tool_calls.append({
                    "id": block.id,
                    "name": block.name,
                    "input": block.input,
                })
        
        return tool_calls
    
    
    def extract_text(self, message: Message) -> str:
        """
        Extract text content from Claude's response.
        
        DESIGN DECISION: Handle mixed content
        Claude can return:
        - Pure text
        - Tool use blocks
        - Mix of text and tool use
        
        This extracts just the text parts.
        
        Args:
            message: Response from Claude API
            
        Returns:
            Concatenated text from all text blocks
            
        Example:
            >>> text = model.extract_text(response)
            >>> print(text)
            "I'll check the user's cart value for you."
        """
        text_parts = []
        
        for block in message.content:
            if isinstance(block, TextBlock):
                text_parts.append(block.text)
        
        return "\n".join(text_parts)
    
    
    def format_tool_result(
        self,
        tool_call_id: str,
        tool_name: str,
        result: Any,
    ) -> Dict[str, Any]:
        """
        Format tool execution result to send back to Claude.
        
        DESIGN DECISION: Claude's tool result format
        After we execute a tool, we need to send results back:
        {
            "type": "tool_result",
            "tool_use_id": "toolu_123",
            "content": "The cart value is $299.99"
        }
        
        Args:
            tool_call_id: ID from the tool_use block
            tool_name: Name of tool that was called
            result: Result from tool execution
            
        Returns:
            Formatted tool result message
            
        Example:
            >>> result_msg = model.format_tool_result(
            ...     "toolu_123",
            ...     "get_user_cart_value",
            ...     {"cart_value": 299.99}
            ... )
        """
        # Convert result to string if it's a dict
        if isinstance(result, dict):
            # Check for errors
            if "error" in result:
                content = f"Error: {result['error']}"
            else:
                # Format as readable text
                content = str(result)
        else:
            content = str(result)
        
        return {
            "type": "tool_result",
            "tool_use_id": tool_call_id,
            "content": content,
        }
    
    
    def execute_tool_loop(
        self,
        initial_message: str,
        system: str,
        tools_dict: Dict[str, Callable],
        tool_schemas: List[Dict[str, Any]],
        max_iterations: int = 10,
    ) -> tuple[str, List[Dict[str, Any]]]:
        """
        Execute a complete tool use loop with Claude.
        
        DESIGN DECISION: Agentic loop pattern
        1. Send user message
        2. Claude responds (maybe with tool calls)
        3. Execute tools
        4. Send results back to Claude
        5. Repeat until Claude gives final answer
        
        This is the CORE of the agent's execution.
        
        Args:
            initial_message: User's question
            system: System prompt (agent role instructions)
            tools_dict: Map of tool names to functions
            tool_schemas: Tool definitions for Claude
            max_iterations: Safety limit on loop iterations
            
        Returns:
            Tuple of (final_answer, tool_call_history)
            
        Example:
            >>> answer, history = model.execute_tool_loop(
            ...     "What is user abc123's cart value?",
            ...     "You are a helpful agent...",
            ...     {"get_user_cart_value": tools.get_user_cart_value},
            ...     [schema_for_get_user_cart_value]
            ... )
            >>> print(answer)
            "User abc123 has $299.99 in their cart."
        """
        # Initialize conversation
        messages = [{"role": "user", "content": initial_message}]
        tool_call_history = []
        
        for iteration in range(max_iterations):
            # Send message to Claude
            response = self.send_message(
                messages=messages,
                system=system,
                tools=tool_schemas,
            )
            
            # Extract tool calls
            tool_calls = self.extract_tool_calls(response)
            
            # If no tool calls, we have final answer
            if not tool_calls:
                final_text = self.extract_text(response)
                return final_text, tool_call_history
            
            # Execute each tool call
            tool_results = []
            
            for tool_call in tool_calls:
                tool_name = tool_call["name"]
                tool_input = tool_call["input"]
                tool_id = tool_call["id"]
                
                # Record tool call
                tool_call_history.append({
                    "tool": tool_name,
                    "input": tool_input,
                })
                
                # Execute tool
                if tool_name in tools_dict:
                    try:
                        result = tools_dict[tool_name](**tool_input)
                        tool_call_history[-1]["result"] = result
                    except Exception as e:
                        result = {"error": str(e)}
                        tool_call_history[-1]["result"] = result
                else:
                    result = {"error": f"Unknown tool: {tool_name}"}
                    tool_call_history[-1]["result"] = result
                
                # Format result for Claude
                tool_result = self.format_tool_result(tool_id, tool_name, result)
                tool_results.append(tool_result)
            
            # Add assistant's response and tool results to conversation
            # CRITICAL: Must maintain proper message structure
            messages.append({
                "role": "assistant",
                "content": response.content,  # Include tool_use blocks
            })
            
            messages.append({
                "role": "user",
                "content": tool_results,  # Tool results
            })
        
        # Hit max iterations
        return "I was unable to complete the task within the iteration limit.", tool_call_history
    
    
    def create_tool_schema(
        self,
        name: str,
        description: str,
        parameters: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Create a tool schema in Claude's format.
        
        DESIGN DECISION: Claude's tool schema format
        Claude expects tools in this format:
        {
            "name": "get_user_cart_value",
            "description": "Get the cart value for a specific user",
            "input_schema": {
                "type": "object",
                "properties": {
                    "user_id": {
                        "type": "string",
                        "description": "User identifier"
                    }
                },
                "required": ["user_id"]
            }
        }
        
        Args:
            name: Tool name (function name)
            description: What the tool does
            parameters: JSON Schema for parameters
            
        Returns:
            Tool schema dict for Claude API
            
        Example:
            >>> schema = model.create_tool_schema(
            ...     name="get_user_cart_value",
            ...     description="Get cart value for a user",
            ...     parameters={
            ...         "type": "object",
            ...         "properties": {
            ...             "user_id": {"type": "string", "description": "User ID"}
            ...         },
            ...         "required": ["user_id"]
            ...     }
            ... )
        """
        return {
            "name": name,
            "description": description,
            "input_schema": parameters,
        }


# ============================================================================
# CRITICAL CONCEPTS EXPLAINED
# ============================================================================
"""
1. MESSAGES FORMAT
   Claude uses a conversational format:
   - User messages: Questions from the user
   - Assistant messages: Responses from Claude
   - Tool results: Results from tool execution
   
   The conversation builds up over multiple turns.

2. TOOL USE FLOW
   User: "What is user abc123's cart value?"
   Claude: [tool_use: get_user_cart_value(user_id="abc123")]
   Agent: Executes tool → {"cart_value": 299.99}
   Agent: Sends result back to Claude
   Claude: "User abc123 has $299.99 in their cart."

3. CONTENT BLOCKS
   Claude's responses contain blocks:
   - TextBlock: Regular text
   - ToolUseBlock: Tool call request
   
   We extract what we need from these blocks.

4. TOOL RESULT FORMAT
   Must match Claude's expected format:
   {
       "type": "tool_result",
       "tool_use_id": "toolu_xxx",  # Must match original tool_use id
       "content": "result as string"
   }

5. ITERATION LIMIT
   Safety mechanism to prevent infinite loops:
   - Claude calls tool
   - Tool returns result
   - Claude decides next action
   - Repeat max 10 times
   - If not done, return error
"""


# ============================================================================
# USAGE EXAMPLES
# ============================================================================
"""
Example 1: Simple question (no tools)
--------------------------------------
model = ClaudeModel()
messages = [{"role": "user", "content": "What is 2+2?"}]
response = model.send_message(messages, system="You are a calculator")
answer = model.extract_text(response)
print(answer)  # "2 + 2 = 4"


Example 2: Question with tools
-------------------------------
model = ClaudeModel()
tools = SignalsTools()

# Define tool schema
tool_schemas = [
    model.create_tool_schema(
        name="get_user_cart_value",
        description="Get cart value for a user",
        parameters={
            "type": "object",
            "properties": {
                "user_id": {"type": "string", "description": "User identifier"}
            },
            "required": ["user_id"]
        }
    )
]

# Execute with tools
answer, history = model.execute_tool_loop(
    initial_message="What is user abc123's cart value?",
    system="You are a helpful agent that queries user data.",
    tools_dict={"get_user_cart_value": tools.get_user_cart_value},
    tool_schemas=tool_schemas,
)

print(answer)  # "User abc123 has $299.99 in their cart."
print(history)  # [{"tool": "get_user_cart_value", "input": {...}, "result": {...}}]


Example 3: Multi-step with tools
---------------------------------
answer, history = model.execute_tool_loop(
    initial_message="Compare cart values for users abc123 and def456",
    system="You are a helpful agent...",
    tools_dict={
        "get_user_cart_value": tools.get_user_cart_value,
        "compare_users": tools.compare_users,
    },
    tool_schemas=[schema1, schema2],
)

# Claude might:
# 1. Call get_user_cart_value for abc123
# 2. Call get_user_cart_value for def456
# 3. Compare results and respond

print(answer)  # "User abc123 has $299.99 and user def456 has $150.00"
"""