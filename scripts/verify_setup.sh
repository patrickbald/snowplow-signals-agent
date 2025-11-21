#!/bin/bash

echo "🔍 Verifying Snowplow Signals Agent Setup"
echo "=========================================="

# Check Python
if command -v python3.11 &> /dev/null; then
    echo "✅ Python 3.11+ installed: $(python3.11 --version)"
else
    echo "❌ Python 3.11+ not found"
    exit 1
fi

# Check Docker
if command -v docker &> /dev/null; then
    echo "✅ Docker installed: $(docker --version)"
else
    echo "❌ Docker not found"
    exit 1
fi

# Check virtual environment
if [[ "$VIRTUAL_ENV" != "" ]]; then
    echo "✅ Virtual environment active: $VIRTUAL_ENV"
else
    echo "⚠️  Virtual environment not active. Run: source venv/bin/activate"
fi

# Check .env file
if [ -f services/agent/.env ]; then
    echo "✅ .env file exists"
    
    # Check for API keys
    if grep -q "your_.*_api_key" services/agent/.env; then
        echo "⚠️  .env file has placeholder API keys - please update"
    else
        echo "✅ API keys appear to be configured"
    fi
else
    echo "❌ .env file not found"
    exit 1
fi

# Check Docker services
echo ""
echo "Checking Docker services..."
docker-compose ps

# Check Redis
if docker exec signals-agent-redis redis-cli ping &> /dev/null; then
    echo "✅ Redis is responding"
else
    echo "❌ Redis not responding"
    exit 1
fi

# Check PostgreSQL
if docker exec signals-agent-postgres pg_isready -U agent &> /dev/null; then
    echo "✅ PostgreSQL is ready"
else
    echo "❌ PostgreSQL not ready"
    exit 1
fi

echo ""
echo "🎉 Setup verification complete!"
echo ""
echo "Next steps:"
echo "  1. Update .env with your API keys"
echo "  2. Run: cd services/agent && source venv/bin/activate"
echo "  3. Continue with Day 2 implementation"
