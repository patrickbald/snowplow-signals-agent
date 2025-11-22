from signals_agent.model import ClaudeModel

print("Testing Claude API...\n")

try:
    model = ClaudeModel()
    print("✅ Model initialized\n")
    
    # Simple test (no tools)
    messages = [{"role": "user", "content": "Say hello in one sentence"}]
    response = model.send_message(messages, system="You are a helpful assistant")
    
    answer = model.extract_text(response)
    print(f"Claude says: {answer}\n")
    
    print("✅ Claude API working!")
    
except Exception as e:
    print(f"❌ Error: {e}")
    print("\nCheck ANTHROPIC_API_KEY in .env")
