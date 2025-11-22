# agent/src/signals_agent/tools.py

"""
Tools that the agent can call to query Snowplow Signals.

DESIGN DECISION: Tool-based architecture
- Each tool is a discrete function with clear purpose
- Tools are composable (can be combined)
- Easy to test in isolation
- Agent selects appropriate tool for each task

Tool Design Pattern:
1. Clear name that describes what it does
2. Type hints for parameters and return values
3. Docstring explaining purpose and usage
4. Error handling with helpful messages
5. Returns structured data (Pydantic models)
"""

from typing import List, Dict, Any, Optional
from signals_agent.signals_client import SignalsClient
from signals_agent.schemas import (
    SignalsAttributeGroup,
    SignalsAttribute,
    AttributeDefinition,
    AvailableAttributes,
)


class SignalsTools:
    """
    Collection of tools for querying Snowplow Signals.
    
    DESIGN DECISION: Class-based tools
    - Shares SignalsClient instance across tools
    - Maintains state if needed
    - Easy to mock for testing
    - Groups related functionality
    
    Alternative: Could be standalone functions
    We chose class-based because:
    - Avoids recreating client for each call
    - Better for future extensions (caching, batching)
    - Clearer organization
    """
    
    def __init__(self, client: Optional[SignalsClient] = None):
        """
        Initialize tools with Signals client.
        
        Args:
            client: Optional SignalsClient instance (creates new if not provided)
        """
        self.client = client or SignalsClient()
    
    # ========================================================================
    # USER ATTRIBUTE TOOLS
    # ========================================================================
    
    def get_user_attributes(
        self,
        user_id: str,
        attributes: List[str],
    ) -> Dict[str, Any]:
        """
        Get specific attributes for a user.
        
        This is the CORE tool - most queries use this.
        
        Args:
            user_id: User identifier (e.g., domain_userid)
            attributes: List of attribute names to retrieve
            
        Returns:
            Dictionary mapping attribute names to values
            
        Example:
            >>> tools.get_user_attributes(
            ...     user_id="abc123",
            ...     attributes=["count_product_views", "total_cart_value"]
            ... )
            {
                "count_product_views": 5,
                "total_cart_value": 299.99
            }
        
        WHY THIS DESIGN:
        - Returns simple dict (easy for LLM to parse)
        - Flexible attribute selection
        - Single API call (efficient)
        """
        try:
            result = self.client.get_user_attributes(
                user_id=user_id,
                attributes=attributes,
            )
            
            # Convert to simple dict for easier LLM consumption
            return {
                attr.name: attr.value
                for attr in result.attributes
            }
            
        except Exception as e:
            return {
                "error": f"Failed to get attributes for user {user_id}: {str(e)}"
            }
    
    
    def get_user_cart_value(self, user_id: str) -> Dict[str, Any]:
        """
        Get cart value for a specific user.
        
        DESIGN DECISION: Convenience wrapper
        - Very common query
        - Single purpose (easier for agent to understand)
        - Could use get_user_attributes, but this is clearer
        
        Args:
            user_id: User identifier
            
        Returns:
            Dictionary with cart value and metadata
            
        Example:
            >>> tools.get_user_cart_value("abc123")
            {
                "user_id": "abc123",
                "cart_value": 299.99,
                "currency": "USD"
            }
        """
        try:
            result = self.get_user_attributes(
                user_id=user_id,
                attributes=["total_cart_value"]
            )
            
            if "error" in result:
                return result
            
            return {
                "user_id": user_id,
                "cart_value": result.get("total_cart_value", 0.0),
                "currency": "USD"
            }
            
        except Exception as e:
            return {
                "error": f"Failed to get cart value for user {user_id}: {str(e)}"
            }
    
    
    def get_user_product_views(self, user_id: str) -> Dict[str, Any]:
        """
        Get product view count for a specific user.
        
        Args:
            user_id: User identifier
            
        Returns:
            Dictionary with product view count
            
        Example:
            >>> tools.get_user_product_views("abc123")
            {
                "user_id": "abc123",
                "product_views": 5
            }
        """
        try:
            result = self.get_user_attributes(
                user_id=user_id,
                attributes=["count_product_views"]
            )
            
            if "error" in result:
                return result
            
            return {
                "user_id": user_id,
                "product_views": result.get("count_product_views", 0)
            }
            
        except Exception as e:
            return {
                "error": f"Failed to get product views for user {user_id}: {str(e)}"
            }
    
    
    def get_user_cart_additions(self, user_id: str) -> Dict[str, Any]:
        """
        Get add-to-cart count for a specific user.
        
        Args:
            user_id: User identifier
            
        Returns:
            Dictionary with cart addition count
            
        Example:
            >>> tools.get_user_cart_additions("abc123")
            {
                "user_id": "abc123",
                "cart_additions": 3
            }
        """
        try:
            result = self.get_user_attributes(
                user_id=user_id,
                attributes=["count_add_to_cart"]
            )
            
            if "error" in result:
                return result
            
            return {
                "user_id": user_id,
                "cart_additions": result.get("count_add_to_cart", 0)
            }
            
        except Exception as e:
            return {
                "error": f"Failed to get cart additions for user {user_id}: {str(e)}"
            }
    
    
    def get_all_user_data(self, user_id: str) -> Dict[str, Any]:
        """
        Get ALL available attributes for a user.
        
        DESIGN DECISION: Full profile tool
        - Useful for "tell me everything about user X"
        - Single query gets complete picture
        - Good for exploration/debugging
        
        Args:
            user_id: User identifier
            
        Returns:
            Dictionary with all user attributes
            
        Example:
            >>> tools.get_all_user_data("abc123")
            {
                "user_id": "abc123",
                "count_product_views": 5,
                "count_add_to_cart": 3,
                "total_cart_value": 299.99
            }
        """
        try:
            result = self.client.get_all_user_attributes(user_id=user_id)
            
            data = {
                "user_id": user_id,
            }
            
            for attr in result.attributes:
                data[attr.name] = attr.value
            
            return data
            
        except Exception as e:
            return {
                "error": f"Failed to get all data for user {user_id}: {str(e)}"
            }
    
    
    # ========================================================================
    # COMPARISON & ANALYSIS TOOLS
    # ========================================================================
    
    def compare_users(
        self,
        user_ids: List[str],
        attributes: List[str],
    ) -> Dict[str, Any]:
        """
        Compare attributes across multiple users.
        
        DESIGN DECISION: Batch comparison
        - Common analysis pattern
        - More efficient than individual queries
        - Returns structured comparison
        
        Args:
            user_ids: List of user identifiers
            attributes: Attributes to compare
            
        Returns:
            Dictionary with comparison data
            
        Example:
            >>> tools.compare_users(
            ...     user_ids=["abc123", "def456"],
            ...     attributes=["cart_value", "product_views"]
            ... )
            {
                "users": {
                    "abc123": {"cart_value": 299.99, "product_views": 5},
                    "def456": {"cart_value": 150.00, "product_views": 3}
                },
                "summary": {
                    "avg_cart_value": 224.99,
                    "avg_product_views": 4
                }
            }
        """
        try:
            users_data = {}
            
            # Query each user
            for user_id in user_ids:
                result = self.get_user_attributes(
                    user_id=user_id,
                    attributes=attributes
                )
                if "error" not in result:
                    users_data[user_id] = result
            
            # Calculate summary statistics
            summary = {}
            for attr in attributes:
                values = [
                    data.get(attr, 0)
                    for data in users_data.values()
                    if isinstance(data.get(attr), (int, float))
                ]
                
                if values:
                    summary[f"avg_{attr}"] = sum(values) / len(values)
                    summary[f"max_{attr}"] = max(values)
                    summary[f"min_{attr}"] = min(values)
            
            return {
                "users": users_data,
                "summary": summary,
                "user_count": len(users_data)
            }
            
        except Exception as e:
            return {
                "error": f"Failed to compare users: {str(e)}"
            }
    
    
    def analyze_user_behavior(self, user_id: str) -> Dict[str, Any]:
        """
        Perform comprehensive behavioral analysis for a user.
        
        DESIGN DECISION: High-level analysis tool
        - Combines multiple attributes
        - Provides interpretation/insights
        - Useful for "analyze user X" queries
        
        Args:
            user_id: User identifier
            
        Returns:
            Dictionary with behavioral analysis
            
        Example:
            >>> tools.analyze_user_behavior("abc123")
            {
                "user_id": "abc123",
                "engagement_level": "high",
                "purchase_intent": "strong",
                "insights": [
                    "User has viewed 5 products",
                    "High cart value of $299.99",
                    "Added 3 items to cart"
                ],
                "recommendations": [
                    "User shows strong purchase intent",
                    "Consider offering free shipping"
                ]
            }
        """
        try:
            # Get all user data
            data = self.get_all_user_data(user_id)
            
            if "error" in data:
                return data
            
            # Analyze engagement
            product_views = data.get("count_product_views", 0)
            cart_additions = data.get("count_add_to_cart", 0)
            cart_value = data.get("total_cart_value", 0.0)
            
            # Determine engagement level
            if product_views >= 5:
                engagement_level = "high"
            elif product_views >= 2:
                engagement_level = "medium"
            else:
                engagement_level = "low"
            
            # Determine purchase intent
            if cart_additions > 0 and cart_value > 100:
                purchase_intent = "strong"
            elif cart_additions > 0:
                purchase_intent = "moderate"
            else:
                purchase_intent = "low"
            
            # Generate insights
            insights = []
            if product_views > 0:
                insights.append(f"User has viewed {product_views} product(s)")
            if cart_additions > 0:
                insights.append(f"Added {cart_additions} item(s) to cart")
            if cart_value > 0:
                insights.append(f"Cart value is ${cart_value:.2f}")
            
            # Generate recommendations
            recommendations = []
            if purchase_intent == "strong":
                recommendations.append("User shows strong purchase intent")
                if cart_value > 100:
                    recommendations.append("Consider offering free shipping to close sale")
            elif engagement_level == "high" and cart_additions == 0:
                recommendations.append("High engagement but no cart additions - consider showing offers")
            
            return {
                "user_id": user_id,
                "engagement_level": engagement_level,
                "purchase_intent": purchase_intent,
                "metrics": {
                    "product_views": product_views,
                    "cart_additions": cart_additions,
                    "cart_value": cart_value,
                },
                "insights": insights,
                "recommendations": recommendations,
            }
            
        except Exception as e:
            return {
                "error": f"Failed to analyze user behavior: {str(e)}"
            }
    
    
    # ========================================================================
    # DISCOVERY TOOLS
    # ========================================================================
    
    def list_available_attributes(self) -> Dict[str, Any]:
        """
        List all available attributes that can be queried.
        
        DESIGN DECISION: Self-documentation
        - Agent can discover what's available
        - Helps with query planning
        - Useful for "what can you tell me about users?"
        
        Returns:
            Dictionary describing available attributes
            
        Example:
            >>> tools.list_available_attributes()
            {
                "attributes": [
                    {
                        "name": "count_product_views",
                        "type": "int32",
                        "description": "Number of product view events"
                    },
                    ...
                ]
            }
        """
        try:
            available = self.client.list_available_attributes()
            
            return {
                "attribute_key": available.attribute_key,
                "attributes": [
                    {
                        "name": attr.name,
                        "type": attr.type,
                        "description": attr.description,
                        "example_value": attr.example_value,
                    }
                    for attr in available.attributes
                ],
                "count": len(available.attributes),
            }
            
        except Exception as e:
            return {
                "error": f"Failed to list available attributes: {str(e)}"
            }
    
    
    def get_tool_descriptions(self) -> Dict[str, str]:
        """
        Get descriptions of all available tools.
        
        DESIGN DECISION: Tool introspection
        - Agent can see what tools it has access to
        - Used by Planning Agent to decide which tools to use
        - Self-documenting system
        
        Returns:
            Dictionary mapping tool names to descriptions
        """
        return {
            "get_user_attributes": "Get specific attributes for a user",
            "get_user_cart_value": "Get the cart value for a specific user",
            "get_user_product_views": "Get product view count for a user",
            "get_user_cart_additions": "Get cart addition count for a user",
            "get_all_user_data": "Get all available attributes for a user",
            "compare_users": "Compare attributes across multiple users",
            "analyze_user_behavior": "Perform comprehensive behavioral analysis",
            "list_available_attributes": "List all queryable attributes",
        }


# ============================================================================
# CRITICAL DESIGN DECISIONS EXPLAINED
# ============================================================================
"""
1. WHY RETURN DICTS INSTEAD OF PYDANTIC MODELS?
   - LLMs work better with simple JSON/dicts
   - Easier to serialize for API responses
   - Still type-safe internally (client uses Pydantic)
   - Can add Pydantic models later if needed

2. WHY CONVENIENCE WRAPPERS (get_user_cart_value)?
   - Clear, single-purpose tools
   - Easier for LLM to select correct tool
   - Better for common queries
   - Agent doesn't need to know attribute names

3. WHY ERROR DICTS INSTEAD OF EXCEPTIONS?
   - Agent needs to handle errors gracefully
   - Returning error dict allows agent to explain to user
   - Prevents agent from crashing
   - Can retry with different approach

4. WHY CLASS-BASED INSTEAD OF FUNCTIONS?
   - Share client instance (efficiency)
   - Easier to mock for testing
   - Can add caching/state if needed
   - Better organization

5. WHY ANALYSIS TOOLS (analyze_user_behavior)?
   - Agent can provide insights, not just data
   - Reduces LLM workload
   - Consistent analysis logic
   - Can be extended with ML models later
"""


# ============================================================================
# USAGE EXAMPLES
# ============================================================================
"""
Example 1: Simple attribute query
----------------------------------
tools = SignalsTools()
result = tools.get_user_cart_value("abc123")
print(result)
# {"user_id": "abc123", "cart_value": 299.99, "currency": "USD"}


Example 2: Full user profile
-----------------------------
tools = SignalsTools()
result = tools.get_all_user_data("abc123")
print(result)
# {
#     "user_id": "abc123",
#     "count_product_views": 5,
#     "count_add_to_cart": 3,
#     "total_cart_value": 299.99
# }


Example 3: Behavioral analysis
-------------------------------
tools = SignalsTools()
result = tools.analyze_user_behavior("abc123")
print(result["engagement_level"])  # "high"
print(result["recommendations"])   # ["User shows strong purchase intent", ...]


Example 4: Compare multiple users
----------------------------------
tools = SignalsTools()
result = tools.compare_users(
    user_ids=["abc123", "def456", "ghi789"],
    attributes=["total_cart_value", "count_product_views"]
)
print(result["summary"]["avg_total_cart_value"])  # 224.99
"""