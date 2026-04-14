#!/bin/bash
set -e

echo "================================================================"
echo "🔧 Golden Config AI — container entrypoint"
echo "================================================================"

if [ -z "$ANTHROPIC_API_KEY" ]; then
    echo "❌ ANTHROPIC_API_KEY is not set. Add it to .env and restart."
    exit 1
fi

if [ -z "$DEMO_REPO_URL" ] || [ -z "$DEMO_MAIN_BRANCH" ] || [ -z "$DEMO_GOLDEN_BRANCH" ]; then
    echo "❌ Missing one of: DEMO_REPO_URL, DEMO_MAIN_BRANCH, DEMO_GOLDEN_BRANCH"
    echo "   Set them in .env and restart."
    exit 1
fi

echo "🌱 Seeding database from env vars..."
python scripts/bootstrap_demo.py

echo ""
echo "🚀 Starting Golden Config AI server on port ${PORT:-3000}..."
echo "================================================================"
exec python main.py
