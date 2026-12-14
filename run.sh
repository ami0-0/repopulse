#!/usr/bin/env bash
set -euo pipefail

echo "==> RepoPulse: build & start"
docker compose up --build -d

echo "==> Waiting for backend health..."
for i in $(seq 1 30); do
  if curl -sf http://localhost:8000/api/health > /dev/null; then
    echo "Backend is healthy."
    break
  fi
  sleep 2
done

echo ""
echo "RepoPulse is running:"
echo "  Frontend:  http://localhost:3000"
echo "  Backend:   http://localhost:8000"
echo "  API docs:  http://localhost:8000/docs"