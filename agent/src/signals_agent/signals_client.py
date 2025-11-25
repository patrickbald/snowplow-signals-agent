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
        attribute_group_name: Optional[str] = None,
        attribute_group_version: Optional[int] = None,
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
            attribute_group_name: Attribute group name (or use SNOWPLOW_SIGNALS_ATTRIBUTE_GROUP env var)
            attribute_group_version: Attribute group version (or use SNOWPLOW_SIGNALS_ATTRIBUTE_VERSION env var)
        """
        self.api_url = api_url or os.getenv("SNOWPLOW_SIGNALS_API_URL")
        self.api_key = api_key or os.getenv("SNOWPLOW_SIGNALS_API_KEY")
        self.api_key_id = api_key_id or os.getenv("SNOWPLOW_SIGNALS_API_KEY_ID")
        self.org_id = org_id or os.getenv("SNOWPLOW_SIGNALS_ORG_ID")
        
        # NEW: Configurable attribute group
        self.configured_group_name = attribute_group_name or os.getenv(
            "SNOWPLOW_SIGNALS_ATTRIBUTE_GROUP",
            "ecom_attributes"  # fallback default
        )
        self.configured_group_version = attribute_group_version or int(
            os.getenv("SNOWPLOW_SIGNALS_ATTRIBUTE_VERSION", "1")
        )
        
        # Validate credentials
        if not all([self.api_url, self.api_key, self.api_key_id, self.org_id]):
            raise ValueError(
                "Missing Signals API credentials. Provide via environment variables or constructor:\n"
                "  SNOWPLOW_SIGNALS_API_URL\n"
                "  SNOWPLOW_SIGNALS_API_KEY\n"
                "  SNOWPLOW_SIGNALS_API_KEY_ID\n"
                "  SNOWPLOW_SIGNALS_ORG_ID\n"
                "Optional:\n"
                "  SNOWPLOW_SIGNALS_ATTRIBUTE_GROUP (default: ecom_attributes)\n"
                "  SNOWPLOW_SIGNALS_ATTRIBUTE_VERSION (default: 1)"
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
    
        # Auto-discover attribute groups
        self._discover_attribute_groups()
    
    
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
        Uses configured group name and version - no hardcoding!
        
        Returns:
            AvailableAttributes with complete group metadata
        """
        try:
            # Query Signals API for the published attribute group
            # Uses configured values from __init__
            group_response = self.client.get_attribute_group(
                name=self.configured_group_name,
                version=self.configured_group_version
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
            raise RuntimeError(
                f"Failed to discover attributes from Signals API: {e}\n"
                f"Attempted group: {self.configured_group_name} v{self.configured_group_version}"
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

    
    def _discover_attribute_groups(self):
        """
        Auto-discover available attribute groups from Signals API.
        Sets instance variables for group name, version, key, and available attributes.
        
        DESIGN DECISION: Graceful fallback
        - Try to discover from API first
        - Fall back to configured values if discovery fails
        - Always inform user what's being used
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
            print(f"📋 Available attributes: {', '.join(self.available_attributes)}")
            
        except Exception as e:
            # Fallback to configured defaults if discovery fails
            print(f"⚠️  Auto-discovery failed: {e}")
            print(f"📋 Using configured defaults:")
            print(f"   Group: {self.configured_group_name} v{self.configured_group_version}")
            
            # Use configured values as fallback
            self.attribute_group_name = self.configured_group_name
            self.attribute_group_version = self.configured_group_version
            self.attribute_key = "domain_userid"  # Safe default
            self.available_attributes = []  # Empty - won't validate
            
            print("   ⚠️  Attribute validation disabled (discovery failed)")
            print("   💡 Check your group name and version in .env or Console")
    
    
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


Example 5: Custom attribute group
----------------------------------
client = SignalsClient(
    attribute_group_name="my_custom_group",
    attribute_group_version=2
)
# Now uses your custom group for discovery
"""