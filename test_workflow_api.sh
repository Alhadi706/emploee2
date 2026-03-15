#!/bin/bash
# Test Workflow Action Engine via HTTP API

set -e

PROJECT_ID="ec2340ff-dc5b-499f-ada4-9e36329ff904"
AUTHORITY_ID="00000000-0000-0000-0000-000000000001"
DECISION_ID="test-decision-$(date +%s)"

echo "=========================================="
echo "Workflow Action Engine - API Test"
echo "=========================================="
echo ""

# Step 1: Health check
echo "[1/3] Checking API health..."
curl -s http://localhost:8000/health | python3 -m json.tool
echo ""
echo ""

# Step 2 Create test decision directly in database (we'll use a known one)
echo "[2/3] Using existing project for workflow trigger..."
echo "  Project ID: $PROJECT_ID"
echo "  Authority ID: $AUTHORITY_ID"
echo ""

# Step 3: Trigger workflow action
echo "[3/3] Triggering workflow action via POST /start-action..."
RESPONSE=$(curl -s -X POST \
  "http://localhost:8000/api/v1/projects/$PROJECT_ID/start-action" \
  -H "X-Authority-ID: $AUTHORITY_ID" \
  -H "Content-Type: application/json" \
  -d "{
    \"decision_id\": \"afa2e7ae-184b-4714-be48-d50cccfa928d\",
    \"initiated_by\": \"http_api_test\"
  }" 2>&1)

echo "$RESPONSE" | python3 -m json.tool
echo ""

if echo "$RESPONSE" | grep -q "action_id"; then
    echo "=========================================="
    echo "✅ Workflow Action Triggered Successfully!"
    echo "=========================================="
else
    echo "=========================================="
    echo "❌ Workflow Action Failed"
    echo "=========================================="
    exit 1
fi
