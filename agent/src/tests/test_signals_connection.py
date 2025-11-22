from signals_agent.signals_client import SignalsClient

print("Testing Signals API connection...\n")

try:
    client = SignalsClient()
    print("✅ Client initialized\n")
    
    # Test connection
    if client.test_connection():
        print("✅ Connection successful!")
        
        # List available attributes
        print("\nAvailable attributes:")
        attrs = client.list_available_attributes()
        for attr in attrs.attributes:
            print(f"  - {attr.name} ({attr.type}): {attr.description}")
    else:
        print("❌ Connection failed - check credentials")
        
except Exception as e:
    print(f"❌ Error: {e}")
    print("\nTroubleshooting:")
    print("1. Check .env file has correct credentials")
    print("2. Verify API URL format (no https:// prefix)")
    print("3. Confirm Signals is enabled in your BDP account")
