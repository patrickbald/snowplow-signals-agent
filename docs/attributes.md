# Snowplow Signals Attributes Reference

## Overview

Snowplow Signals computes real-time behavioral attributes from your event stream. This agent can query these attributes to answer questions about user behavior.

## Attribute Key

All attributes in this project are keyed by:
- **`domain_userid`** - Snowplow's first-party user identifier (cookie-based)

This identifier persists across sessions for anonymous users.

## Available Attributes

Based on the demo e-commerce store configuration:

### 1. `count_product_views`

**Type:** `int32`  
**Description:** Total number of product view events for this user  
**Source Events:** `product_view`  
**Example Value:** `5`

**Use Cases:**
- Identify highly engaged browsers
- Segment users by exploration behavior
- Detect potential bot traffic (unusually high counts)

**Agent Queries:**
```
"How many products has user abc123 viewed?"
"Show me users with more than 10 product views"
```

---

### 2. `count_add_to_cart`

**Type:** `int32`  
**Description:** Total number of add-to-cart events for this user  
**Source Events:** `add_to_cart`  
**Example Value:** `3`

**Use Cases:**
- Measure purchase intent
- Identify cart abandonment (high add-to-cart, no purchase)
- Calculate conversion funnel metrics

**Agent Queries:**
```
"How many items has user abc123 added to cart?"
"Find users who added items but didn't purchase"
```

---

### 3. `total_cart_value`

**Type:** `float64`  
**Description:** Sum of all product prices from add-to-cart events (in USD)  
**Source Events:** `add_to_cart`  
**Example Value:** `299.99`

**Use Cases:**
- Identify high-value potential customers
- Calculate average cart value
- Trigger interventions for high-value carts
- Segment by purchase power

**Agent Queries:**
```
"What is user abc123's total cart value?"
"Find users with cart value over $100"
"What's the average cart value?"
```

---

## Attribute Computation

### How Attributes Are Calculated

Signals computes these attributes in real-time as events flow through your pipeline:

```
Event Stream → Snowflake → Signals Streaming Engine → Computed Attributes
```

**Processing Time:**
- Typical latency: 30 seconds - 5 minutes
- First-time computation: May take 5-10 minutes
- Updates: Near real-time as new events arrive

### Attribute Lifecycle

1. **Event Captured:** User interacts with demo store
2. **Event Tracked:** Snowplow JS tracker sends event
3. **Event Landed:** Event arrives in Snowflake
4. **Attribute Computed:** Signals processes and updates attribute
5. **Queryable:** Agent can retrieve via API

## Querying Attributes

### Via Agent (Natural Language)

```bash
# Single attribute
uv run signals-agent "What is user ba8a5539-57ea-4b04-98d3-ad2e69e6a155's cart value?"

# Multiple attributes
uv run signals-agent "Analyze behavior for user ba8a5539-57ea-4b04-98d3-ad2e69e6a155"

# Discovery
uv run signals-agent "What attributes are available?"
```

### Via Python (Programmatic)

```python
from signals_agent.signals_client import SignalsClient

client = SignalsClient()

# Get specific attributes
result = client.get_user_attributes(
    user_id="ba8a5539-57ea-4b04-98d3-ad2e69e6a155",
    attributes=["count_product_views", "total_cart_value"]
)

# Get all attributes
result = client.get_all_user_attributes("ba8a5539-57ea-4b04-98d3-ad2e69e6a155")
```

### Via Tools (Agent Functions)

```python
from signals_agent.tools import SignalsTools
from signals_agent.signals_client import SignalsClient

tools = SignalsTools(SignalsClient())

# Convenience methods
cart_value = tools.get_user_cart_value("ba8a5539-57ea-4b04-98d3-ad2e69e6a155")
product_views = tools.get_user_product_views("ba8a5539-57ea-4b04-98d3-ad2e69e6a155")

# Full analysis with insights
analysis = tools.analyze_user_behavior("ba8a5539-57ea-4b04-98d3-ad2e69e6a155")
```

## Understanding Attribute Values

### Normal Ranges (Demo Store)

Based on typical user behavior in the demo store:

| Attribute | Low | Medium | High | Very High |
|-----------|-----|--------|------|-----------|
| `count_product_views` | 1-3 | 4-10 | 11-20 | 20+ |
| `count_add_to_cart` | 1 | 2-3 | 4-5 | 5+ |
| `total_cart_value` | $0-50 | $50-150 | $150-300 | $300+ |

### Interpreting Combinations

**High Intent Buyer:**
- High `count_product_views` (10+)
- High `count_add_to_cart` (4+)
- High `total_cart_value` ($200+)

**Window Shopper:**
- High `count_product_views` (15+)
- Low `count_add_to_cart` (1-2)
- Low `total_cart_value` ($0-50)

**Cart Abandoner:**
- Medium `count_product_views` (5-10)
- Medium `count_add_to_cart` (2-3)
- Medium `total_cart_value` ($100+)
- No purchase event (not tracked in these attributes)

## Extending Attributes

### Adding New Attributes

To add custom attributes to your Signals configuration:

1. **Define in Signals Console:**
   - Go to Signals → Attributes
   - Click "Create Attribute"
   - Define name, type, and computation logic

2. **Deploy Attribute:**
   - Test in staging
   - Deploy to production
   - Wait for initial computation

3. **Update Agent:**
   - Attributes are auto-discovered via `list_available_attributes()`
   - No code changes needed
   - Agent will automatically know about new attributes

### Common Attribute Types

**Counters (int32):**
- Event counts
- Session counts
- Feature usage counts

**Sums (float64):**
- Revenue totals
- Duration totals
- Quantity totals

**Averages (float64):**
- Average session duration
- Average order value
- Average items per order

**Time-based (timestamp):**
- First seen
- Last seen
- Last purchase

**Categorical (string):**
- Last product viewed
- Favorite category
- User segment

## Attribute Performance

### Query Performance

- **Single user, single attribute:** ~50-100ms
- **Single user, all attributes:** ~100-200ms
- **Multiple users comparison:** ~200-500ms per user

### Best Practices

1. **Request only needed attributes:**
   ```python
   # Good - specific attributes
   client.get_user_attributes(user_id, ["total_cart_value"])
   
   # Less efficient - all attributes when only one needed
   client.get_all_user_attributes(user_id)
   ```

2. **Batch user queries when possible:**
   ```python
   # Use compare_users for multiple users
   tools.compare_users(
       user_ids=["user1", "user2", "user3"],
       attributes=["total_cart_value"]
   )
   ```

3. **Cache results when appropriate:**
   - Attributes update in near real-time
   - Cache for 30-60 seconds if multiple queries needed
   - Don't cache for critical interventions

## Troubleshooting

### Attributes Return None

**Causes:**
- Attributes not deployed in Signals console
- No events processed yet for this user
- User ID doesn't exist
- Attribute computation still in progress

**Solutions:**
1. Check Signals console → Attributes → Status
2. Verify events are flowing (check Signals Inspector)
3. Wait 5-10 minutes for initial computation
4. Generate more events from demo store

### Attribute Values Seem Wrong

**Causes:**
- Events not classified correctly
- Attribute logic misconfigured
- Time window issues (if using windowed attributes)

**Solutions:**
1. Check event classification in Signals
2. Verify attribute computation logic
3. Check Signals logs for errors
4. Test with known user behavior

### Performance Issues

**Causes:**
- Querying too many attributes at once
- Large number of events for user
- Network latency

**Solutions:**
1. Request only needed attributes
2. Use batch queries for multiple users
3. Add timeout handling
4. Check Signals API status

## API Reference

### SignalsClient Methods

```python
# List all available attributes
list_available_attributes() -> AvailableAttributes

# Get specific attributes for a user
get_user_attributes(user_id: str, attributes: List[str]) -> SignalsAttributeGroup

# Get all attributes for a user
get_all_user_attributes(user_id: str) -> SignalsAttributeGroup

# Test API connection
test_connection() -> bool
```

### SignalsTools Methods

```python
# Convenience wrappers
get_user_cart_value(user_id: str) -> dict
get_user_product_views(user_id: str) -> dict
get_user_cart_additions(user_id: str) -> dict

# Comprehensive queries
get_all_user_data(user_id: str) -> dict
compare_users(user_ids: List[str], attributes: List[str]) -> dict
analyze_user_behavior(user_id: str) -> dict

# Discovery
list_available_attributes() -> dict
```

## Related Resources

- **Signals Documentation:** https://docs.snowplow.io/docs/signals/
- **Agent Usage Guide:** [agent_usage.md](./agent_usage.md)
- **Setup Guide:** [setup.md](./setup.md)