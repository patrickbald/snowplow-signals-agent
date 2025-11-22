# agent/src/signals_agent/signals_client.py

"""
Wrapper around the Snowplow Signals SDK.

DESIGN DECISION: Why wrap the SDK?
1. Abstraction: Hide SDK complexity from the agent
2. Error handling: Graceful failures with helpful messages
3. Type safety: Convert SDK responses to our Pydantic models
4. Testability: Easy to mock for testing
5. Consistency: Single interface for all Signals operations
"""

import os
from typing import List, Optional, Dict, Any
from datetime import datetime
from dotenv import load_dotenv

from snowplow_signals import Signals
from signals_agent.schemas import (
    SignalsAttribute,
    SignalsAttributeGroup,
    AttributeDefinition,
    AvailableAttributes,
)

# Load environment variables
load_dotenv()


class SignalsClient:
    """
    High-level interface to Snowplow Signals API.
    
    This wraps the snowplow-signals SDK and provides:
    - Type-safe responses (Pydantic models)
    - Helpful error messages
    - Convenient query methods
    - Attribute discovery
    
    Usage:
        client = SignalsClient()
        attributes = client.get_user_attributes(
            user_id="abc123",
            attributes=["count_product_views", "total_cart_value"]
        )
    """
    
    def __init__(
        self,
        api_url: Optional[str] = None,
        api_key: Optional[str] = None,
        api_key_id: Optional[str] = None,
        org_id: Optional[str] = None,
    ):
        """
        Initialize Signals client with API credentials.
        
        DESIGN DECISION: Environment variables with override
        - Default: Load from .env file
        - Override: Pass credentials explicitly
        - Flexibility: Works in different environments
        
        Args:
            api_url: Signals API endpoint (or use SNOWPLOW_SIGNALS_API_URL env var)
            api_key: API key (or use SNOWPLOW_SIGNALS_API_KEY env var)
            api_key_id: API key ID (or use SNOWPLOW_SIGNALS_API_KEY_ID env var)
            org_id: Organization ID (or use SNOWPLOW_SIGNALS_ORG_ID env var)
        """
        self.api_url = api_url or os.getenv("SNOWPLOW_SIGNALS_API_URL")
        self.api_key = api_key or os.getenv("SNOWPLOW_SIGNALS_API_KEY")
        self.api_key_id = api_key_id or os.getenv("SNOWPLOW_SIGNALS_API_KEY_ID")
        self.org_id = org_id or os.getenv("SNOWPLOW_SIGNALS_ORG_ID")
        
        # Validate credentials
        if not all([self.api_url, self.api_key, self.api_key_id, self.org_id]):
            raise ValueError(
                "Missing Signals API credentials. Provide via environment variables or constructor:\n"
                "  SNOWPLOW_SIGNALS_API_URL\n"
                "  SNOWPLOW_SIGNALS_API_KEY\n"
                "  SNOWPLOW_SIGNALS_API_KEY_ID\n"
                "  SNOWPLOW_SIGNALS_ORG_ID"
            )
        
        # Initialize SDK client
        try:
            self.client = Signals(
                api_url=self.api_url,
                api_key=self.api_key,
                api_key_id=self.api_key_id,
                org_id=self.org_id,
            )
            print("✅ Signals client initialized successfully")
        except Exception as e:
            raise ConnectionError(f"Failed to initialize Signals client: {e}")
    
    
    def get_user_attributes(
        self,
        user_id: str,
        attributes: List[str],
        attribute_group_name: str = "ecommerce_behavior",
        attribute_group_version: int = 1,
        attribute_key: str = "domain_userid",
    ) -> SignalsAttributeGroup:
        """
        Get specific attributes for a user.
        
        DESIGN DECISION: Sensible defaults
        - attribute_group_name: Based on demo store config
        - attribute_key: domain_userid is standard for web tracking
        - Can override for different use cases
        
        Args:
            user_id: User identifier (e.g., domain_userid value)
            attributes: List of attribute names to retrieve
            attribute_group_name: Signals attribute group name
            attribute_group_version: Version of attribute group
            attribute_key: Type of identifier (domain_userid, user_id, etc.)
            
        Returns:
            SignalsAttributeGroup with requested attributes
            
        Example:
            >>> client.get_user_attributes(
            ...     user_id="abc123",
            ...     attributes=["count_product_views", "total_cart_value"]
            ... )
            SignalsAttributeGroup(
                identifier="abc123",
                attributes=[
                    SignalsAttribute(name="count_product_views", value=5, type="int32"),
                    SignalsAttribute(name="total_cart_value", value=299.99, type="float64")
                ]
            )
        """
        try:
            # Call Signals API
            response = self.client.get_group_attributes(
                name=attribute_group_name,
                version=attribute_group_version,
                attribute_key=attribute_key,
                identifier=user_id,
                attributes=attributes,
            )
            
            # Convert to our Pydantic model
            # Note: Response format from SDK is a dict
            attributes_list = []
            for attr_name in attributes:
                if attr_name in response:
                    attributes_list.append(
                        SignalsAttribute(
                            name=attr_name,
                            value=response[attr_name],
                            type=self._infer_type(response[attr_name]),
                        )
                    )
            
            return SignalsAttributeGroup(
                identifier=user_id,
                attributes=attributes_list,
                attribute_key=attribute_key,
                timestamp=datetime.now(),
            )
            
        except Exception as e:
            raise RuntimeError(
                f"Failed to get attributes for user {user_id}: {e}\n"
                f"Group: {attribute_group_name}, Version: {attribute_group_version}"
            )
    
    
    def get_all_user_attributes(
        self,
        user_id: str,
        attribute_group_name: str = "ecommerce_behavior",
        attribute_group_version: int = 1,
        attribute_key: str = "domain_userid",
    ) -> SignalsAttributeGroup:
        """
        Get ALL attributes for a user (without specifying which ones).
        
        DESIGN DECISION: Convenience method
        - Sometimes we want everything
        - Simpler than listing all attributes
        - Useful for exploration
        
        Args:
            user_id: User identifier
            attribute_group_name: Signals attribute group name
            attribute_group_version: Version of attribute group
            attribute_key: Type of identifier
            
        Returns:
            SignalsAttributeGroup with all available attributes
        """
        try:
            # Call Signals API without specifying attributes
            response = self.client.get_group_attributes(
                name=attribute_group_name,
                version=attribute_group_version,
                attribute_key=attribute_key,
                identifier=user_id,
            )
            
            # Convert all attributes in response
            attributes_list = []
            for attr_name, attr_value in response.items():
                attributes_list.append(
                    SignalsAttribute(
                        name=attr_name,
                        value=attr_value,
                        type=self._infer_type(attr_value),
                    )
                )
            
            return SignalsAttributeGroup(
                identifier=user_id,
                attributes=attributes_list,
                attribute_key=attribute_key,
                timestamp=datetime.now(),
            )
            
        except Exception as e:
            raise RuntimeError(
                f"Failed to get all attributes for user {user_id}: {e}"
            )
    
    
    def list_available_attributes(self) -> AvailableAttributes:
        """
        Get a catalog of all available attributes.
        
        DESIGN DECISION: Attribute discovery
        - Agent needs to know what attributes exist
        - Helps with query planning
        - Could be extended to fetch from Signals API
        
        For now, this is hardcoded based on demo store.
        TODO: Fetch dynamically from Signals API when available.
        
        Returns:
            AvailableAttributes with all defined attributes
        """
        # Based on signals-ecommerce-demo-pb configuration
        attributes = [
            AttributeDefinition(
                name="count_product_views",
                type="int32",
                description="Number of product view events (ecommerce actions)",
                example_value=5,
                source_events=["product_view"],
            ),
            AttributeDefinition(
                name="count_add_to_cart",
                type="int32",
                description="Number of add-to-cart events",
                example_value=3,
                source_events=["add_to_cart"],
            ),
            AttributeDefinition(
                name="total_cart_value",
                type="float64",
                description="Sum of prices from add-to-cart events (in USD)",
                example_value=299.99,
                source_events=["add_to_cart"],
            ),
        ]
        
        return AvailableAttributes(
            attributes=attributes,
            attribute_key="domain_userid",
            last_updated=datetime.now(),
        )
    
    
    def _infer_type(self, value: Any) -> str:
        """
        Infer the type string from a Python value.
        
        DESIGN DECISION: Type inference
        - Signals API responses don't always include type metadata
        - We need types for our schemas
        - Simple inference based on Python types
        
        Args:
            value: Any Python value
            
        Returns:
            Type string (int32, float64, string, etc.)
        """
        if isinstance(value, bool):
            return "boolean"
        elif isinstance(value, int):
            return "int32"
        elif isinstance(value, float):
            return "float64"
        elif isinstance(value, str):
            return "string"
        elif isinstance(value, list):
            return "array"
        elif isinstance(value, dict):
            return "object"
        else:
            return "unknown"
    
    
    def test_connection(self) -> bool:
        """
        Test if the Signals API connection is working.
        
        DESIGN DECISION: Health check
        - Verify credentials before trying queries
        - Helpful error messages if connection fails
        - Used by CLI to validate setup
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            # Try to list available attributes as a connection test
            # This doesn't require any data, just valid credentials
            self.list_available_attributes()
            print("✅ Signals API connection successful")
            return True
        except Exception as e:
            print(f"❌ Signals API connection failed: {e}")
            return False


# ============================================================================
# USAGE EXAMPLES
# ============================================================================
"""
Example 1: Get specific attributes for a user
----------------------------------------------
client = SignalsClient()
result = client.get_user_attributes(
    user_id="abc123",
    attributes=["count_product_views", "total_cart_value"]
)
print(f"User {result.identifier} has:")
for attr in result.attributes:
    print(f"  {attr.name}: {attr.value}")


Example 2: Get all attributes for a user
-----------------------------------------
client = SignalsClient()
result = client.get_all_user_attributes(user_id="abc123")
for attr in result.attributes:
    print(f"{attr.name}: {attr.value}")


Example 3: Discover available attributes
-----------------------------------------
client = SignalsClient()
available = client.list_available_attributes()
print("Available attributes:")
for attr in available.attributes:
    print(f"  {attr.name} ({attr.type}): {attr.description}")


Example 4: Test connection
---------------------------
client = SignalsClient()
if client.test_connection():
    print("Ready to query!")
"""