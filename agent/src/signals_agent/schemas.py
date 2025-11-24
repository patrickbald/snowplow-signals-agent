# agent/src/signals_agent/schemas.py

"""
Pydantic schemas for type-safe data handling.

DESIGN DECISION: Why Pydantic?
- Type safety: Catch errors at runtime
- Validation: Ensure data matches expected format
- Documentation: Schema serves as documentation
- IDE support: Autocomplete and type hints
- JSON serialization: Easy API integration
"""

from typing import List, Dict, Any, Optional, Literal
from pydantic import BaseModel, Field
from datetime import datetime


# ============================================================================
# Signals API Response Models
# ============================================================================

class SignalsAttribute(BaseModel):
    """
    Represents a single attribute value from Signals.
    
    Example:
    {
        "name": "count_product_views",
        "value": 5,
        "type": "int32"
    }
    """
    name: str = Field(description="Attribute name")
    value: Any = Field(description="Attribute value (type varies)")
    type: str = Field(description="Data type (int32, float64, string, etc.)")


class SignalsAttributeGroup(BaseModel):
    """
    Response from Signals API when querying an attribute group.
    
    Example query:
    signals.get_group_attributes(
        name="ecommerce_behavior",
        version=1,
        attribute_key="domain_userid",
        identifier="abc123",
        attributes=["count_product_views", "total_cart_value"]
    )
    """
    identifier: str = Field(description="User identifier (e.g., domain_userid)")
    attributes: List[SignalsAttribute] = Field(description="List of attributes")
    attribute_key: str = Field(description="Type of identifier used")
    timestamp: Optional[datetime] = Field(None, description="When attributes were computed")


class SignalsIntervention(BaseModel):
    """
    Represents a Signals intervention that was triggered.
    
    Interventions fire when user behavior matches specific criteria.
    Example: "User viewed >3 products → show discount"
    """
    intervention_name: str = Field(description="Name of the intervention")
    trigger_condition: str = Field(description="What triggered it")
    triggered_at: datetime = Field(description="When it fired")
    user_identifier: str = Field(description="Which user")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional context")


# ============================================================================
# Agent Task Models
# ============================================================================

class Task(BaseModel):
    """
    A single task in the agent's plan.
    
    DESIGN DECISION: Task-based decomposition
    - Complex query → broken into manageable tasks
    - Each task has clear success criteria
    - Agent validates completion before moving on
    
    Example:
    Query: "Show me high-value users who haven't purchased"
    Tasks:
    1. Get list of users with high cart value
    2. Filter for users with no purchase events
    3. Format results for display
    """
    id: int = Field(description="Unique task ID")
    description: str = Field(description="What needs to be done")
    status: Literal["pending", "in_progress", "completed", "failed"] = Field(
        default="pending",
        description="Current task status"
    )
    result: Optional[str] = Field(None, description="Task result/output")
    reasoning: Optional[str] = Field(None, description="Why this task is needed")
    

class TaskList(BaseModel):
    """
    Collection of tasks that form a complete plan.
    
    The Planning Agent creates this from user queries.
    """
    tasks: List[Task] = Field(description="Ordered list of tasks")
    overall_goal: str = Field(description="What we're trying to accomplish")


# ============================================================================
# Tool Call Models
# ============================================================================

class ToolCall(BaseModel):
    """
    Represents a tool being called by the agent.
    
    DESIGN DECISION: Structured tool calls
    - Tool name identifies which function to call
    - Parameters provide inputs
    - Result stores output
    - Reasoning explains why this tool was chosen
    """
    tool_name: str = Field(description="Name of tool to call")
    parameters: Dict[str, Any] = Field(description="Tool input parameters")
    result: Optional[Any] = Field(None, description="Tool output")
    reasoning: str = Field(description="Why this tool was selected")


# ============================================================================
# Agent State Models
# ============================================================================

class AgentState(BaseModel):
    """
    Tracks the agent's current state during execution.
    
    DESIGN DECISION: Explicit state management
    - Prevents infinite loops (step counter)
    - Tracks history for debugging
    - Enables resumption if interrupted
    - Provides context to each agent component
    """
    current_task_id: Optional[int] = Field(None, description="Active task ID")
    tasks: List[Task] = Field(default_factory=list, description="All tasks")
    tool_calls: List[ToolCall] = Field(default_factory=list, description="Tool execution history")
    step_count: int = Field(default=0, description="Total steps taken")
    is_complete: bool = Field(default=False, description="Whether goal is achieved")
    final_answer: Optional[str] = Field(None, description="Final response to user")


# ============================================================================
# Query Models
# ============================================================================

class UserQuery(BaseModel):
    """
    The user's input query to the agent.
    
    Examples:
    - "How many users viewed products today?"
    - "Show me users with cart value > $100"
    - "What's the average cart value?"
    """
    query: str = Field(description="User's question")
    timestamp: datetime = Field(default_factory=datetime.now, description="When query was made")
    session_id: Optional[str] = Field(None, description="Conversation session ID")


class QueryResult(BaseModel):
    """
    The agent's complete response to a query.
    
    Includes both the answer and execution metadata.
    """
    query: str = Field(description="Original question")
    answer: str = Field(description="Agent's response")
    tasks_completed: int = Field(description="Number of tasks executed")
    tools_used: List[str] = Field(description="Tools that were called")
    execution_time_seconds: float = Field(description="How long it took")
    success: bool = Field(description="Whether query was answered successfully")


# ============================================================================
# Signals Configuration Models
# ============================================================================

class AttributeDefinition(BaseModel):
    """
    Defines an available Signals attribute.
    
    Used to tell the agent what attributes exist and what they mean.
    This helps the agent choose the right attributes to query.
    """
    name: str = Field(description="Attribute name")
    type: str = Field(description="Data type")
    description: str = Field(description="What this attribute represents")
    example_value: Any = Field(description="Example value")
    source_events: List[str] = Field(description="Which events generate this attribute")


class AvailableAttributes(BaseModel):
    """
    Complete catalog of attributes the agent can query.
    
    DESIGN DECISION: Attribute discovery
    - Agent knows what's available
    - Can suggest relevant attributes
    - Validates queries against schema
    """
    attributes: List[AttributeDefinition] = Field(description="All available attributes")
    attribute_key: str = Field(description="Primary identifier (e.g., domain_userid)")
    last_updated: datetime = Field(default_factory=datetime.now)

class AvailableAttributes(BaseModel):
    """Available attributes and their metadata - now includes group info"""
    attribute_group_name: str  # NEW
    version: int  # NEW
    attribute_key: str  # NEW
    attributes: List[AttributeDefinition]
    last_updated: datetime

# ============================================================================
# CRITICAL CONCEPT: Why These Schemas Matter
# ============================================================================
"""
These schemas serve multiple purposes:

1. TYPE SAFETY
   - Python catches type errors before runtime
   - Prevents passing wrong data types to Signals API
   
2. DOCUMENTATION
   - Schema = living documentation
   - New developers understand data structures
   
3. VALIDATION
   - Pydantic validates all data automatically
   - Bad data fails fast with clear errors
   
4. IDE SUPPORT
   - Autocomplete works correctly
   - Type hints help during development
   
5. API INTEGRATION
   - Easy serialization to/from JSON
   - Clean interface with Signals SDK

"""