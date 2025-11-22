# Snowplow Signals Agent - Usage Guide

## Overview

The Snowplow Signals Agent is an AI-powered CLI tool that answers natural language questions about user behavior by querying Snowplow Signals attributes in real-time.

## Quick Start

### Interactive Mode

Launch the agent in interactive mode for a conversation-style experience:

```bash
cd ~/projects/snowplow-signals-agent/agent
uv run signals-agent
```

You'll see a prompt where you can ask questions:

```
🔵 Snowplow Signals Agent
Ask me anything about your users' behavior...

> What is user ba8a5539-57ea-4b04-98d3-ad2e69e6a155's cart value?

Analyzing user behavior...
✅ The user's total cart value is $149.99
```

Type `exit`, `quit`, or press `Ctrl+C` to exit.

### Single Query Mode

Run a single query and exit:

```bash
uv run signals-agent "What is user abc123's cart value?"
```

This is useful for scripting or integration with other tools.

## How the Agent Works

### Multi-Agent Architecture

The agent uses a specialized multi-agent pattern inspired by Dexter:

1. **Planning Agent:** Breaks your question into actionable tasks
2. **Action Agent:** Selects and executes the right tools
3. **Validation Agent:** Verifies tasks completed successfully
4. **Answer Agent:** Synthesizes results into natural language

Example flow:
```
Your query: "Compare cart values for users abc123 and def456"
    ↓
Planning: [Task 1: Get cart for abc123, Task 2: Get cart for def456, Task 3: Compare]
    ↓
Action: Execute get_user_cart_value for each user
    ↓
Validation: Check both users returned data
    ↓
Answer: "User abc123 has $149.99 and user def456 has $89.50"
```

### Available Tools

The agent has access to 8 specialized tools:

1. **get_user_attributes** - Get specific attributes for a user
2. **get_user_cart_value** - Quick cart value lookup
3. **get_user_product_views** - Quick product view count
4. **get_user_cart_additions** - Quick add-to-cart count
5. **get_all_user_data** - Complete user profile
6. **compare_users** - Multi-user comparison
7. **analyze_user_behavior** - Behavioral analysis with insights
8. **list_available_attributes** - Discover available attributes

The agent automatically selects the best tool(s) for your query.

## Example Queries

### Basic Attribute Queries

**Get a single attribute:**
```
> What is user ba8a5539-57ea-4b04-98d3-ad2e69e6a155's cart value?
> How many products has user abc123 viewed?
> How many items did user xyz789 add to cart?
```

**Get multiple attributes:**
```
> Show me all data for user ba8a5539-57ea-4b04-98d3-ad2e69e6a155
> What's the cart value and product views for user abc123?
```

### Comparison Queries

**Compare multiple users:**
```
> Compare users abc123 and def456
> Show me cart values for users abc123, def456, and xyz789
> Which user has viewed more products: abc123 or def456?
```

### Analysis Queries

**Behavioral insights:**
```
> Analyze behavior for user ba8a5539-57ea-4b04-98d3-ad2e69e6a155
> Is user abc123 likely to purchase?
> What does user def456's behavior tell us?
```

### Discovery Queries

**Learn what's available:**
```
> What attributes are available?
> What can you tell me about users?
> What data do you have access to?
```

## Understanding Responses

### Successful Queries

The agent will provide natural language responses:

```
> What is user abc123's cart value?

✅ User abc123 has a total cart value of $149.99, based on 3 items added to their cart.
```

### No Data Available

If Signals doesn't have data for a user:

```
> What is user unknown123's cart value?

⚠️ I couldn't find any cart data for user unknown123. This could mean:
- The user hasn't added items to cart yet
- The user ID doesn't exist
- Signals is still processing their events
```

### Error Handling

If something goes wrong, the agent explains:

```
> What is user invalid-id's cart value?

❌ Error: Unable to retrieve data for user invalid-id. 
Please check that the user ID is valid and try again.
```

## Advanced Usage

### Using Specific User IDs

Always use the actual `domain_userid` from your Snowplow events:

```bash
# Good - actual user ID from events
uv run signals-agent "What is user ba8a5539-57ea-4b04-98d3-ad2e69e6a155's cart value?"

# Won't work - made up ID
uv run signals-agent "What is user test123's cart value?"
```

### Finding User IDs

To find real user IDs:

1. **From demo store:**
   - Open browser DevTools → Application → Cookies
   - Look for `_sp_id` cookie
   - Extract `domain_userid` value

2. **From Snowplow events:**
   - Check Network tab for Snowplow collector requests
   - Find `domain_userid` in event payload

3. **From Signals console:**
   - Navigate to Signals → Users
   - View list of users with computed attributes

### Batch Queries

For analyzing multiple users, use comparison queries:

```bash
uv run signals-agent "Compare cart values for users abc123, def456, xyz789, and lmn456"
```

The agent will query all users and present results in a formatted table.

## Integration Examples

### Shell Scripting

```bash
#!/bin/bash

# Check high-value users
USERS=("user1" "user2" "user3")

for user in "${USERS[@]}"; do
    echo "Checking $user..."
    uv run signals-agent "What is user $user's cart value?"
done
```

### Python Integration

```python
from signals_agent.tools import SignalsTools
from signals_agent.signals_client import SignalsClient

# Initialize
client = SignalsClient()
tools = SignalsTools(client)

# Query programmatically
users = ["abc123", "def456", "xyz789"]
for user in users:
    result = tools.get_user_cart_value(user)
    print(f"{user}: ${result.get('cart_value', 0)}")
```

### API Integration (Future)

The agent is designed to be wrapped in a REST API:

```python
# Future implementation
from fastapi import FastAPI
from signals_agent.agent import Agent

app = FastAPI()

@app.post("/query")
async def query_agent(query: str):
    agent = Agent()
    result = agent.run(query)
    return {"answer": result}
```

## Performance Considerations

### Response Times

Typical response times:
- **Simple queries** (single attribute): 2-5 seconds
- **Complex queries** (multiple users/attributes): 5-15 seconds
- **Analysis queries** (with insights): 10-20 seconds

Response time includes:
- LLM processing (2-10 seconds)
- Signals API calls (50-200ms per call)
- Agent orchestration (1-3 seconds)

### Rate Limits

The agent respects Signals API rate limits:
- **Queries per minute:** Typically 60-100
- **Concurrent queries:** Limited by API configuration

For high-volume usage, implement caching or batch processing.

### Optimization Tips

1. **Be specific in queries:**
   ```
   # Faster - specific attribute
   "What is user abc123's cart value?"
   
   # Slower - requires more processing
   "Tell me everything about user abc123"
   ```

2. **Batch user comparisons:**
   ```
   # Efficient - single query for multiple users
   "Compare users abc123, def456, and xyz789"
   
   # Less efficient - multiple separate queries
   "What is user abc123's cart value?"
   "What is user def456's cart value?"
   ```

3. **Use convenience tools directly (in code):**
   ```python
   # Faster - direct tool call
   tools.get_user_cart_value("abc123")
   
   # Slower - full agent with LLM
   agent.run("What is user abc123's cart value?")
   ```

## Troubleshooting

### "Could not connect to Anthropic API"

**Problem:** Missing or invalid Anthropic API key

**Solution:**
```bash
# Check your .env file
cat agent/.env | grep ANTHROPIC_API_KEY

# Should show: ANTHROPIC_API_KEY=sk-ant-...
# If missing, add it and try again
```

### "Could not connect to Signals API"

**Problem:** Missing or invalid Signals credentials

**Solution:**
```bash
# Test connection directly
uv run python -c "from signals_agent.signals_client import SignalsClient; print(SignalsClient().test_connection())"

# Check credentials in .env
cat agent/.env | grep SNOWPLOW_SIGNALS
```

### Agent Returns "I don't know"

**Problem:** Query too vague or data not available

**Solutions:**
1. Be more specific about what you want
2. Include actual user IDs in your query
3. Verify Signals has data for those users
4. Try a simpler query first

### Agent Seems Stuck

**Problem:** Long processing time or hung

**Solutions:**
1. Wait up to 30 seconds for complex queries
2. Press `Ctrl+C` to cancel
3. Try a simpler query
4. Check network connection
5. Restart agent if problem persists

### Unexpected Results

**Problem:** Agent gives wrong or odd answers

**Solutions:**
1. Verify user IDs are correct
2. Check Signals data directly (see attributes.md)
3. Rephrase your query more clearly
4. Report the issue with query + response

## Best Practices

### Query Writing

**Do:**
- ✅ Use complete user IDs: "user ba8a5539-57ea-4b04-98d3-ad2e69e6a155"
- ✅ Be specific: "What is cart value" not "Tell me about this user"
- ✅ Use natural language: "How many products viewed" works great
- ✅ Ask one thing at a time for fastest results

**Don't:**
- ❌ Use partial IDs: "user ba8a55" won't work
- ❌ Ask multiple unrelated questions in one query
- ❌ Assume user IDs without checking
- ❌ Use placeholder IDs like "user1" or "test"

### Data Privacy

**Important:** User IDs (domain_userid) are anonymous but should still be treated carefully:
- Don't share user IDs publicly
- Don't log queries with user IDs in public places
- Follow your organization's data governance policies
- Consider anonymizing user IDs in examples/documentation

### Monitoring Usage

Track your agent usage:
- Monitor Signals API usage in Signals console
- Track Anthropic API usage at console.anthropic.com
- Log queries and responses for debugging
- Set up alerts for errors or unusual patterns

## Getting Help

### Debug Mode

Enable verbose logging for troubleshooting:

```bash
# Set environment variable for debug mode
export AGENT_DEBUG=true
uv run signals-agent "your query"
```

This will show:
- Task breakdown from Planning Agent
- Tool selections from Action Agent
- Raw tool responses
- Validation results
- Final answer synthesis

### Common Issues

See setup.md for installation and configuration troubleshooting.

See attributes.md for data and attribute issues.

### Support Resources

- **Documentation:** Read all docs in docs/ folder
- **Examples:** Check examples/ folder (if available)
- **Issues:** Report bugs on GitHub
- **Snowplow Support:** https://docs.snowplow.io/docs/signals/

## What's Next?

### Extending the Agent

The agent is designed to be extensible:

1. **Add custom tools** in tools.py
2. **Add custom prompts** in prompts.py
3. **Add custom attributes** in Signals console (auto-discovered)
4. **Integrate with other systems** via Python API

### Future Features

Planned enhancements:
- Aggregation queries ("average cart value across all users")
- Time-based queries ("users active in last 24 hours")
- Segment queries ("high-value users")
- Export results to CSV/JSON
- Scheduled reports
- Webhook integrations

### Contributing

To contribute:
1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Submit a pull request

## Examples Gallery

### E-commerce Analytics

```
> Analyze behavior for user abc123

Based on the available data:
- Product Views: 12 (high engagement)
- Cart Additions: 4 (strong purchase intent)
- Cart Value: $249.99 (high value)

This user shows strong purchase intent with high engagement 
and a substantial cart value. Consider:
- Free shipping offer to encourage checkout
- Reminder email about cart items
- Cross-sell recommendations
```

### User Segmentation

```
> Compare users abc123, def456, and xyz789

User Comparison:
┌──────────┬───────────────┬─────────────┬─────────────┐
│ User     │ Product Views │ Cart Adds   │ Cart Value  │
├──────────┼───────────────┼─────────────┼─────────────┤
│ abc123   │ 12            │ 4           │ $249.99     │
│ def456   │ 3             │ 1           │ $49.99      │
│ xyz789   │ 25            │ 2           │ $89.99      │
└──────────┴───────────────┴─────────────┴─────────────┘

abc123 shows the highest purchase intent with balanced 
browsing and cart activity. xyz789 is browsing heavily 
but converting less to cart additions.
```

### Quick Lookups

```
> What is user abc123's cart value?
✅ $249.99

> How many products has user def456 viewed?
✅ 3 products

> What attributes are available?
✅ Available attributes:
   • count_product_views (int32)
   • count_add_to_cart (int32)  
   • total_cart_value (float64)
```

---

**Last Updated:** November 22, 2025
**Version:** 1.0.0