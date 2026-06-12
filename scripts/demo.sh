#!/bin/bash
set -e

echo "=== Multi-Agent Deep Researcher — Demo Setup ==="

if [ -z "$OPENROUTER_API_KEY" ]; then
  echo "ERROR: OPENROUTER_API_KEY is not set. Copy .env.example to .env and fill it in."
  exit 1
fi
if [ -z "$TAVILY_API_KEY" ]; then
  echo "ERROR: TAVILY_API_KEY is not set."
  exit 1
fi

if [ ! -f "backend/data/wiki/competitor/cursor-profile.md" ]; then
  echo "Seeding Intelligence Memory (first-time setup)..."
  cd backend && python ../scripts/seed_wiki.py && cd ..
  echo "Wiki seeded."
else
  echo "Intelligence Memory already seeded."
fi

echo "Starting backend and frontend..."
docker-compose up --build
