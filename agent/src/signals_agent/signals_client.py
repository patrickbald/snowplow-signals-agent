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
    
        self._discover_attribute_groups()
    
    # signals_client.py

    def get_user_attributes(
        self,
        user_id: str,
        attributes: List[str],
    ) -> SignalsAttributeGroup:
        """
        Get specific attributes for a user.
        Uses auto-discovered configuration (no need to pass group name, version, key).
        
        Args:
            user_id: User identifier
            attributes: List of attribute names to retrieve
            
        Returns:
            SignalsAttributeGroup with requested attributes
            
        Example:
            >>> client.get_user_attributes(
            ...     user_id="ba8a5539-57ea-4b04-98d3-ad2e69e6a155",
            ...     attributes=["count_product_views", "total_cart_value"]
            ... )
        """
        # Validate requested attributes exist
        if self.available_attributes:  # Only validate if we have the list
            invalid_attrs = [a for a in attributes if a not in self.available_attributes]
            if invalid_attrs:
                raise ValueError(
                    f"Unknown attributes: {invalid_attrs}. "
                    f"Available: {self.available_attributes}"
                )
        
        try:
            # Use discovered configuration (no hardcoded values!)
            response = self.client.get_group_attributes(
                name=self.attribute_group_name,
                version=self.attribute_group_version,
                attribute_key=self.attribute_key,
                identifier=user_id,
                attributes=attributes,
            )
            
            # Parse response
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
                attribute_key=self.attribute_key,
                timestamp=datetime.now(),
            )
            
        except Exception as e:
            raise RuntimeError(
                f"Failed to get attributes for user {user_id}: {e}\n"
                f"Group: {self.attribute_group_name}, Version: {self.attribute_group_version}"
            )
    
    # signals_client.py

    def get_all_user_attributes(self, user_id: str) -> SignalsAttributeGroup:
        """
        Get all available attributes for a user.
        Uses auto-discovered attribute list.
        
        Args:
            user_id: The user identifier (domain_userid)
            
        Returns:
            SignalsAttributeGroup with all attributes
        """
        try:
            # Use discovered available attributes
            if not self.available_attributes:
                raise RuntimeError("No attributes discovered. Check Signals configuration.")
            
            # Get all discovered attributes
            return self.get_user_attributes(user_id, self.available_attributes)
            
        except Exception as e:
            raise RuntimeError(
                f"Failed to get all attributes for user {user_id}: {e}"
            )
    
    
    def list_available_attributes(self) -> AvailableAttributes:
        """
        Discover attributes directly from Signals API.
        Queries what's actually published - no hardcoding!
        
        Returns:
            AvailableAttributes with complete group metadata
        """
        try:
            # Query Signals API for the published attribute group
            # TODO: Make group name/version configurable or discover all groups
            group_response = self.client.get_attribute_group(
                name='ecom_attributes',
                version=1
            )
            
            # Extract attribute key name
            attribute_key = group_response.attribute_key.name
            
            # Parse attributes from response
            attributes = []
            for attr in group_response.attributes:
                # Extract source events
                source_events = [event.name for event in attr.events] if attr.events else []
                
                # Build AttributeDefinition
                attributes.append(
                    AttributeDefinition(
                        name=attr.name,
                        type=attr.type,
                        description=attr.description or f"{attr.aggregation} of {attr.name}",
                        example_value=None,  # API doesn't provide examples
                        source_events=source_events
                    )
                )
            
            return AvailableAttributes(
                attribute_group_name=group_response.name,
                version=group_response.version,
                attribute_key=attribute_key,
                attributes=attributes,
                last_updated=datetime.now()
            )
            
        except Exception as e:
            raise RuntimeError(f"Failed to discover attributes from Signals API: {e}")
    
    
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

    def _discover_attribute_groups(self):
        """
        Auto-discover available attribute groups from Signals API.
        Sets instance variables for group name, version, key, and available attributes.
        """
        try:
            # Get metadata from list_available_attributes
            metadata = self.list_available_attributes()
            
            # Store as instance variables (replaces hardcoded defaults)
            self.attribute_group_name = metadata.attribute_group_name
            self.attribute_group_version = metadata.version
            self.attribute_key = metadata.attribute_key
            self.available_attributes = [attr.name for attr in metadata.attributes]
            
            # Pretty print what was discovered
            print(f"📊 Discovered attribute group: {self.attribute_group_name} v{self.attribute_group_version}")
            print(f"🔑 Attribute key: {self.attribute_key}")
            print(f"📝 Available attributes: {', '.join(self.available_attributes)}")
            
        except Exception as e:
            # Fallback to safe defaults if discovery fails
            print(f"⚠️  Auto-discovery failed: {e}")
            print("📁 Using fallback defaults")
            self.attribute_group_name = "ecom_attributes"
            self.attribute_group_version = 1
            self.attribute_key = "domain_userid"
            self.available_attributes = []
    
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