#!/bin/bash
# Quick verification test for Workflow Action Engine
# Saves results to file to avoid terminal issues

RESULT_FILE="/tmp/workflow_test_result.json"
LOG_FILE="/tmp/workflow_test.log"

echo "Testing Workflow Action Engine - $(date)" > "$LOG_FILE"
echo "=================================================" >> "$LOG_FILE"

# Test the endpoint
curl -s -X POST "http://localhost:8000/api/v1/projects/ec2340ff-dc5b-499f-ada4-9e36329ff904/start-action" \
  -H "X-Authority-ID: 00000000-0000-0000-0000-000000000001" \
  -H "Content-Type: application/json" \
  -d '{"decision_id":"afa2e7ae-184b-4714-be48-d50cccfa928d","initiated_by":"final_verification"}' \
  > "$RESULT_FILE" 2>&1

echo "" >> "$LOG_FILE"
echo "Response saved to: $RESULT_FILE" >> "$LOG_FILE"
echo "Response content:" >> "$LOG_FILE"
cat "$RESULT_FILE" >> "$LOG_FILE"

echo ""
echo "Test complete. Results:"
echo "Log: $LOG_FILE"
echo "JSON: $RESULT_FILE"
echo ""
echo "Content:"
cat "$RESULT_FILE"
