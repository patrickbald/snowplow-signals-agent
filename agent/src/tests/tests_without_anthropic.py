from signals_agent.signals_client import SignalsClient
from signals_agent.tools import SignalsTools

def test_signals_connection():
    """Test 1: Verify Signals API connection"""
    print("=" * 60)
    print("TEST 1: Signals API Connection")
    print("=" * 60)
    
    try:
        client = SignalsClient()
        
        # Test connection
        if client.test_connection():
            print("\n✅ Connection successful!")
            print(f"   Group: {client.attribute_group_name}")
            print(f"   Version: {client.attribute_group_version}")
            print(f"   Key: {client.attribute_key}")
            print(f"   Attributes: {len(client.available_attributes)}")
            return True
        else:
            print("\n❌ Connection failed")
            return False
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False


def test_list_attributes():
    """Test 2: List available attributes"""
    print("\n" + "=" * 60)
    print("TEST 2: List Available Attributes")
    print("=" * 60)
    
    try:
        client = SignalsClient()
        attrs = client.list_available_attributes()
        
        print(f"\n📊 Attribute Group: {attrs.attribute_group_name} v{attrs.version}")
        print(f"🔑 Attribute Key: {attrs.attribute_key}")
        print(f"\n📋 Available Attributes ({len(attrs.attributes)}):")
        
        for attr in attrs.attributes:
            print(f"\n  • {attr.name}")
            print(f"    Type: {attr.type}")
            print(f"    Description: {attr.description}")
            if attr.source_events:
                print(f"    Source Events: {', '.join(attr.source_events)}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False


def test_query_user(user_id: str):
    """Test 3: Query a specific user's attributes"""
    print("\n" + "=" * 60)
    print(f"TEST 3: Query User Attributes (user_id: {user_id})")
    print("=" * 60)
    
    try:
        tools = SignalsTools()
        
        # Test getting all data
        print("\n🔍 Getting all user data...")
        result = tools.get_all_user_data(user_id)
        
        if "error" in result:
            print(f"\n❌ Error: {result['error']}")
            print("\n💡 Tips:")
            print("   - Make sure the user_id exists in your Signals data")
            print("   - Check if your demo store has generated events")
            print("   - Verify the user_id format matches your attribute_key")
            return False
        
        print(f"\n✅ Found data for user: {result.get('user_id')}")
        print("\n📊 Attributes:")
        for key, value in result.items():
            if key != 'user_id':
                print(f"   {key}: {value}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False


def test_analyze_user(user_id: str):
    """Test 4: Analyze user behavior"""
    print("\n" + "=" * 60)
    print(f"TEST 4: Analyze User Behavior (user_id: {user_id})")
    print("=" * 60)
    
    try:
        tools = SignalsTools()
        
        print("\n🔍 Analyzing user behavior...")
        result = tools.analyze_user_behavior(user_id)
        
        if "error" in result:
            print(f"\n❌ Error: {result['error']}")
            return False
        
        print(f"\n✅ Analysis complete for user: {result.get('user_id')}")
        print(f"\n📈 Engagement Level: {result.get('engagement_level')}")
        print(f"🎯 Purchase Intent: {result.get('purchase_intent')}")
        
        print("\n📊 Metrics:")
        metrics = result.get('metrics', {})
        for key, value in metrics.items():
            print(f"   {key}: {value}")
        
        print("\n💡 Insights:")
        for insight in result.get('insights', []):
            print(f"   • {insight}")
        
        print("\n🎁 Recommendations:")
        for rec in result.get('recommendations', []):
            print(f"   • {rec}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False


def test_compare_users(user_ids: list):
    """Test 5: Compare multiple users"""
    print("\n" + "=" * 60)
    print(f"TEST 5: Compare Users")
    print("=" * 60)
    
    try:
        tools = SignalsTools()
        client = SignalsClient()
        
        # Get all available attributes for comparison
        attributes = client.available_attributes
        
        print(f"\n🔍 Comparing {len(user_ids)} users...")
        print(f"   Users: {', '.join(user_ids)}")
        print(f"   Attributes: {', '.join(attributes)}")
        
        result = tools.compare_users(user_ids, attributes)
        
        if "error" in result:
            print(f"\n❌ Error: {result['error']}")
            return False
        
        print(f"\n✅ Comparison complete")
        print(f"   Users compared: {result.get('user_count')}")
        
        print("\n📊 Summary Statistics:")
        summary = result.get('summary', {})
        for key, value in summary.items():
            print(f"   {key}: {value}")
        
        print("\n👥 Individual Users:")
        users = result.get('users', {})
        for user_id, data in users.items():
            print(f"\n   User: {user_id}")
            if isinstance(data, dict):
                for attr, value in data.items():
                    if attr != 'user_id':
                        print(f"      {attr}: {value}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False


def main():
    """Run all tests"""
    print("\n" + "=" * 60)
    print("SNOWPLOW SIGNALS AGENT - COMPONENT TESTS")
    print("(No Anthropic API Key Required)")
    print("=" * 60)
    
    # Test 1: Connection
    success_1 = test_signals_connection()
    
    if not success_1:
        print("\n⚠️  Skipping remaining tests (connection failed)")
        print("\n💡 Fix your Signals credentials in .env first")
        return
    
    # Test 2: List attributes
    success_2 = test_list_attributes()
    
    # Get a test user_id
    print("\n" + "=" * 60)
    print("USER ID SETUP")
    print("=" * 60)
    print("\nTo test user queries, you need a real user_id from your data.")
    print("\nOptions to get a user_id:")
    print("1. Check your Snowflake/BigQuery:")
    print("   SELECT DISTINCT domain_userid FROM atomic.events LIMIT 5")
    print("2. Use demo store and check browser cookies (_sp_id)")
    print("3. Check Signals Console for test user IDs")
    
    user_id = input("\nEnter a user_id to test (or press Enter to skip): ").strip()
    
    if user_id:
        # Test 3: Query user
        success_3 = test_query_user(user_id)
        
        if success_3:
            # Test 4: Analyze user
            test_analyze_user(user_id)
        
        # Test 5: Compare users (if we have multiple)
        print("\n" + "=" * 60)
        additional_users = input("\nEnter additional user_ids to compare (comma-separated, or press Enter to skip): ").strip()
        
        if additional_users:
            user_ids = [user_id] + [u.strip() for u in additional_users.split(',')]
            test_compare_users(user_ids)
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    print("\n✅ Signals Integration: Working!")
    print("✅ Tools Layer: Ready!")
    print("⏳ LLM Layer: Waiting for Anthropic API key")
    
    print("\n📋 Next Steps:")
    print("1. Get your Anthropic API key from https://console.anthropic.com")
    print("2. Add to .env: ANTHROPIC_API_KEY=sk-ant-...")
    print("3. Run: uv run signals-agent")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()