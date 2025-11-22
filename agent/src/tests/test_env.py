import os
from dotenv import load_dotenv

load_dotenv()

print("Checking environment variables...\n")

required_vars = [
    "ANTHROPIC_API_KEY",
    "SNOWPLOW_SIGNALS_API_URL",
    "SNOWPLOW_SIGNALS_API_KEY",
    "SNOWPLOW_SIGNALS_API_KEY_ID",
    "SNOWPLOW_SIGNALS_ORG_ID",
]

all_present = True
for var in required_vars:
    value = os.getenv(var)
    if value:
        # Mask the value for security
        masked = value[:8] + "..." if len(value) > 8 else "***"
        print(f"✅ {var}: {masked}")
    else:
        print(f"❌ {var}: NOT SET")
        all_present = False

if all_present:
    print("\n✅ All environment variables are set")
else:
    print("\n❌ Some environment variables are missing")
    print("\nCreate/update agent/.env with:")
    print("  ANTHROPIC_API_KEY=your_key")
    print("  SNOWPLOW_SIGNALS_API_URL=your_url")
    print("  SNOWPLOW_SIGNALS_API_KEY=your_key")
    print("  SNOWPLOW_SIGNALS_API_KEY_ID=your_key_id")
    print("  SNOWPLOW_SIGNALS_ORG_ID=your_org_id")
