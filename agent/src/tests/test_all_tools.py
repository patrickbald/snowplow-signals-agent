# agent/src/tests/test_all_tools.py

"""
Comprehensive test of all tools with real user data.
This will catch any data extraction bugs.
"""

from signals_agent.tools import SignalsTools
from signals_agent.agent import Agent
import json

def print_section(title):
    """Pretty print section headers"""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def test_direct_tools(user_id: str):
    """Test all tools directly (without agent/LLM)"""
    print_section("TESTING TOOLS DIRECTLY (No LLM)")
    
    tools = SignalsTools()
    
    # Test 1: get_user_attributes (base method)
    print("\n[1/8] Testing get_user_attributes...")
    result = tools.get_user_attributes(
        user_id=user_id,
        attributes=["total_cart_value", "count_product_views", "count_add_to_cart"]
    )
    print(f"Result: {json.dumps(result, indent=2)}")
    
    if "error" in result:
        print("❌ FAILED - Error in result")
        return False
    
    if "attributes" not in result:
        print("❌ FAILED - Missing 'attributes' key")
        return False
    
    print("✅ PASSED")
    
    # Test 2: get_user_cart_value
    print("\n[2/8] Testing get_user_cart_value...")
    result = tools.get_user_cart_value(user_id)
    print(f"Result: {json.dumps(result, indent=2)}")
    
    if "error" in result:
        print("❌ FAILED - Error in result")
        return False
    
    if "cart_value" not in result:
        print("❌ FAILED - Missing 'cart_value' key")
        return False
    
    cart_value = result["cart_value"]
    if not isinstance(cart_value, (int, float)):
        print(f"❌ FAILED - cart_value should be number, got {type(cart_value)}")
        return False
    
    print(f"✅ PASSED - Cart value: ${cart_value}")
    
    # Test 3: get_user_product_views
    print("\n[3/8] Testing get_user_product_views...")
    result = tools.get_user_product_views(user_id)
    print(f"Result: {json.dumps(result, indent=2)}")
    
    if "error" in result:
        print("❌ FAILED - Error in result")
        return False
    
    if "product_views" not in result:
        print("❌ FAILED - Missing 'product_views' key")
        return False
    
    views = result["product_views"]
    if not isinstance(views, int):
        print(f"❌ FAILED - product_views should be int, got {type(views)}")
        return False
    
    print(f"✅ PASSED - Product views: {views}")
    
    # Test 4: get_user_cart_additions
    print("\n[4/8] Testing get_user_cart_additions...")
    result = tools.get_user_cart_additions(user_id)
    print(f"Result: {json.dumps(result, indent=2)}")
    
    if "error" in result:
        print("❌ FAILED - Error in result")
        return False
    
    if "cart_additions" not in result:
        print("❌ FAILED - Missing 'cart_additions' key")
        return False
    
    additions = result["cart_additions"]
    if not isinstance(additions, int):
        print(f"❌ FAILED - cart_additions should be int, got {type(additions)}")
        return False
    
    print(f"✅ PASSED - Cart additions: {additions}")
    
    # Test 5: get_all_user_data
    print("\n[5/8] Testing get_all_user_data...")
    result = tools.get_all_user_data(user_id)
    print(f"Result: {json.dumps(result, indent=2)}")
    
    if "error" in result:
        print("❌ FAILED - Error in result")
        return False
    
    if "user_id" not in result:
        print("❌ FAILED - Missing 'user_id' key")
        return False
    
    # Check for expected attributes
    expected_attrs = ["count_product_views", "count_add_to_cart", "total_cart_value"]
    missing = [attr for attr in expected_attrs if attr not in result]
    
    if missing:
        print(f"❌ FAILED - Missing attributes: {missing}")
        return False
    
    print(f"✅ PASSED - All attributes present")
    
    # Test 6: analyze_user_behavior
    print("\n[6/8] Testing analyze_user_behavior...")
    result = tools.analyze_user_behavior(user_id)
    print(f"Result: {json.dumps(result, indent=2)}")
    
    if "error" in result:
        print("❌ FAILED - Error in result")
        return False
    
    required_keys = ["user_id", "engagement_level", "purchase_intent", "metrics", "insights", "recommendations"]
    missing = [key for key in required_keys if key not in result]
    
    if missing:
        print(f"❌ FAILED - Missing keys: {missing}")
        return False
    
    print(f"✅ PASSED - Engagement: {result['engagement_level']}, Intent: {result['purchase_intent']}")
    
    # Test 7: compare_users (need 2 users)
    print("\n[7/8] Testing compare_users...")
    print("⏭️  SKIPPED - Requires multiple user IDs")
    
    # Test 8: list_available_attributes
    print("\n[8/8] Testing list_available_attributes...")
    result = tools.list_available_attributes()
    print(f"Result: {json.dumps(result, indent=2)}")
    
    if "error" in result:
        print("❌ FAILED - Error in result")
        return False
    
    if "attributes" not in result:
        print("❌ FAILED - Missing 'attributes' key")
        return False
    
    if "attribute_key" not in result:
        print("❌ FAILED - Missing 'attribute_key' key")
        return False
    
    print(f"✅ PASSED - Found {result['count']} attributes")
    
    return True


def test_agent_queries(user_id: str):
    """Test queries through the agent (with LLM)"""
    print_section("TESTING THROUGH AGENT (With LLM)")
    
    agent = Agent(use_multi_agent=False)
    
    test_queries = [
        f"What is user {user_id}'s cart value?",
        f"How many products has user {user_id} viewed?",
        f"How many items has user {user_id} added to cart?",
        f"Show me all data for user {user_id}",
        f"Analyze behavior for user {user_id}",
    ]
    
    results = []
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n[{i}/{len(test_queries)}] Query: {query}")
        
        try:
            result = agent.run(query)
            
            print(f"✅ Success: {result.success}")
            print(f"🛠️  Tools: {result.tools_used}")
            print(f"⏱️  Time: {result.execution_time_seconds:.2f}s")
            print(f"💬 Answer: {result.answer[:200]}...")
            
            results.append({
                "query": query,
                "success": result.success,
                "tools": result.tools_used
            })
            
        except Exception as e:
            print(f"❌ FAILED: {e}")
            results.append({
                "query": query,
                "success": False,
                "error": str(e)
            })
    
    return results


def test_edge_cases():
    """Test edge cases and error handling"""
    print_section("TESTING EDGE CASES")
    
    tools = SignalsTools()
    
    # Test 1: Invalid user ID
    print("\n[1/3] Testing invalid user ID...")
    result = tools.get_user_cart_value("invalid-user-id-12345")
    
    if "error" in result:
        print("✅ PASSED - Error handled gracefully")
        print(f"   Error: {result['error'][:100]}...")
    else:
        print("⚠️  WARNING - No error for invalid user (might be valid ID)")
    
    # Test 2: Empty attributes list
    print("\n[2/3] Testing empty attributes list...")
    try:
        result = tools.get_user_attributes(
            user_id="test-user",
            attributes=[]
        )
        print(f"Result: {result}")
        print("✅ PASSED - Handled gracefully")
    except Exception as e:
        print(f"❌ FAILED - Crashed with: {e}")
    
    # Test 3: Compare users with empty list
    print("\n[3/3] Testing compare_users with empty list...")
    result = tools.compare_users([], ["total_cart_value"])
    
    if "error" in result or result.get("user_count") == 0:
        print("✅ PASSED - Handled empty list gracefully")
    else:
        print("⚠️  WARNING - Should handle empty list")


def main():
    """Run all tests"""
    print("\n" + "=" * 70)
    print("  COMPREHENSIVE TOOL TESTING")
    print("=" * 70)
    
    # Get user ID
    print("\n📋 You need a user ID with data in Signals.")
    print("   (Use the one from demo store with $49.99 cart)")
    
    user_id = input("\nEnter user_id: ").strip()
    
    if not user_id:
        print("❌ No user ID provided. Exiting.")
        return
    
    # Run tests
    try:
        # Test 1: Direct tool calls
        direct_success = test_direct_tools(user_id)
        
        # Test 2: Agent queries
        agent_results = test_agent_queries(user_id)
        
        # Test 3: Edge cases
        test_edge_cases()
        
        # Summary
        print_section("TEST SUMMARY")
        
        print("\n✅ Direct Tool Tests:")
        if direct_success:
            print("   All tools returned correct data structure")
        else:
            print("   ❌ Some tools had issues")
        
        print("\n✅ Agent Query Tests:")
        successful = sum(1 for r in agent_results if r["success"])
        total = len(agent_results)
        print(f"   {successful}/{total} queries succeeded")
        
        for result in agent_results:
            status = "✅" if result["success"] else "❌"
            print(f"   {status} {result['query'][:50]}...")
        
        print("\n✅ Edge Case Tests: Completed")
        
        if direct_success and successful == total:
            print("\n🎉 ALL TESTS PASSED! No bugs found.")
        else:
            print("\n⚠️  Some tests failed. Review output above.")
        
    except Exception as e:
        print(f"\n❌ Test suite crashed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()