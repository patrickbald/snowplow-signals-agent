"""
Test the complete agent with a real Anthropic API key.
"""

from signals_agent.agent import Agent

def test_simple_query():
    """Test 1: Simple tool-less query"""
    print("=" * 60)
    print("TEST 1: Simple Query (No Tools)")
    print("=" * 60)
    
    try:
        agent = Agent(use_multi_agent=False)
        
        # Test without tools - just Claude responding
        result = agent.run("What is 2 + 2?")
        
        print(f"\n📝 Query: {result.query}")
        print(f"💬 Answer: {result.answer}")
        print(f"⏱️  Time: {result.execution_time_seconds:.2f}s")
        print(f"🛠️  Tools Used: {result.tools_used}")
        print(f"✅ Success: {result.success}")
        
        return result.success
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False


def test_list_attributes():
    """Test 2: Query available attributes"""
    print("\n" + "=" * 60)
    print("TEST 2: List Available Attributes (Tool Use)")
    print("=" * 60)
    
    try:
        agent = Agent(use_multi_agent=False)
        
        result = agent.run("What attributes can you query?")
        
        print(f"\n📝 Query: {result.query}")
        print(f"💬 Answer: {result.answer}")
        print(f"⏱️  Time: {result.execution_time_seconds:.2f}s")
        print(f"🛠️  Tools Used: {result.tools_used}")
        print(f"✅ Success: {result.success}")
        
        # Check if it actually called the tool
        if "list_available_attributes" in result.tools_used:
            print("\n✅ Tool was called successfully!")
        else:
            print("\n⚠️  Tool wasn't called - Claude might have answered from memory")
        
        return result.success
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False


def test_user_query():
    """Test 3: Query a specific user"""
    print("\n" + "=" * 60)
    print("TEST 3: Query User Data (Real Signals Query)")
    print("=" * 60)
    
    # Get a user ID
    print("\n⚠️  You need a real user_id from your Signals data.")
    print("Options to get one:")
    print("1. Check your warehouse: SELECT DISTINCT domain_userid FROM atomic.events LIMIT 5")
    print("2. Check browser cookies in demo store (_sp_id)")
    print("3. Use a test user_id if you know one")
    
    user_id = input("\nEnter a user_id to test (or press Enter to skip): ").strip()
    
    if not user_id:
        print("\n⏭️  Skipping user query test")
        return True
    
    try:
        agent = Agent(use_multi_agent=False)
        
        # Test with real user
        query = f"What is user {user_id}'s cart value?"
        print(f"\n🔍 Testing query: {query}")
        
        result = agent.run(query)
        
        print(f"\n📝 Query: {result.query}")
        print(f"💬 Answer: {result.answer}")
        print(f"⏱️  Time: {result.execution_time_seconds:.2f}s")
        print(f"🛠️  Tools Used: {result.tools_used}")
        print(f"✅ Success: {result.success}")
        
        # Check for errors in the answer
        if "error" in result.answer.lower() or "not found" in result.answer.lower():
            print("\n⚠️  User might not exist or have no data")
            print("💡 Try a different user_id or check your Signals data")
        
        return result.success
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False


def test_complex_query():
    """Test 4: Complex multi-turn query"""
    print("\n" + "=" * 60)
    print("TEST 4: Complex Query (No User ID)")
    print("=" * 60)
    
    try:
        agent = Agent(use_multi_agent=False)
        
        # Query without user ID - should prompt gracefully
        result = agent.run("Show me high-value users")
        
        print(f"\n📝 Query: {result.query}")
        print(f"💬 Answer: {result.answer}")
        print(f"⏱️  Time: {result.execution_time_seconds:.2f}s")
        print(f"🛠️  Tools Used: {result.tools_used}")
        print(f"✅ Success: {result.success}")
        
        # Claude should explain the limitation
        if "user" in result.answer.lower() and ("id" in result.answer.lower() or "specific" in result.answer.lower()):
            print("\n✅ Claude correctly explained the limitation!")
        else:
            print("\n⚠️  Response might not explain limitation clearly")
        
        return result.success
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False


def main():
    """Run all tests"""
    print("\n" + "=" * 60)
    print("SNOWPLOW SIGNALS AGENT - FULL INTEGRATION TEST")
    print("=" * 60)
    print("\nTesting with Anthropic API key...")
    
    results = []
    
    # Test 1: Simple query
    results.append(("Simple Query", test_simple_query()))
    
    # Test 2: List attributes
    results.append(("List Attributes", test_list_attributes()))
    
    # Test 3: User query (optional)
    results.append(("User Query", test_user_query()))
    
    # Test 4: Complex query
    results.append(("Complex Query", test_complex_query()))
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    for test_name, success in results:
        status = "✅ PASSED" if success else "❌ FAILED"
        print(f"{status} - {test_name}")
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    print(f"\n{passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! Your agent is working!")
        print("\n📋 Next steps:")
        print("1. Run interactive mode: uv run signals-agent")
        print("2. Try single queries: uv run signals-agent 'your question'")
        print("3. Test with real user IDs from your data")
    else:
        print("\n⚠️  Some tests failed. Check the errors above.")
        print("💡 Common issues:")
        print("   - Invalid API key")
        print("   - Missing Signals credentials")
        print("   - User ID doesn't exist in Signals")


if __name__ == "__main__":
    main()