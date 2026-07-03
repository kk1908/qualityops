#!/usr/bin/env bash
# =============================================================
#  QualityOps API Test Suite
#  Usage:  bash test_api.sh
#  Requires: curl, jq (optional but recommended)
# =============================================================

BASE="http://localhost:8000"
API="$BASE/api/qualityops"
PASS=0
FAIL=0
JQ=$(command -v jq &>/dev/null && echo "jq ." || echo "cat")

sep() { echo; echo "────────────────────────────────────────"; }
ok()  { echo "  ✅  PASS: $1"; ((PASS++)); }
fail(){ echo "  ❌  FAIL: $1"; ((FAIL++)); }

check_status() {
  local label=$1 expected=$2 actual=$3
  if [ "$actual" -eq "$expected" ] 2>/dev/null; then ok "$label (HTTP $actual)"
  else fail "$label — expected HTTP $expected, got HTTP $actual"; fi
}

sep
echo "QualityOps API Test Suite"
echo "Base URL: $BASE"
sep

# ── TEST 1: Health check ──────────────────────────────────────
echo
echo "TEST 1 — Health check"
resp=$(curl -s -w "\n%{http_code}" "$BASE/health")
body=$(echo "$resp" | head -n -1)
code=$(echo "$resp" | tail -n1)
check_status "GET /health" 200 "$code"
echo "$body" | $JQ 2>/dev/null || echo "$body"

# ── TEST 2: List sample jobs ──────────────────────────────────
sep
echo "TEST 2 — List sample jobs"
resp=$(curl -s -w "\n%{http_code}" "$API/sample-jobs")
body=$(echo "$resp" | head -n -1)
code=$(echo "$resp" | tail -n1)
check_status "GET /sample-jobs" 200 "$code"
echo "$body" | $JQ 2>/dev/null | head -20 || echo "$body"

# ── TEST 3: Simulate sample_01 (high-quality job → approve/warn) ──
sep
echo "TEST 3 — Simulate sample_01 (clean professional job)"
resp=$(curl -s -w "\n%{http_code}" -X POST "$API/simulate" \
  -H "Content-Type: application/json" \
  -d '{"sample_job_id": "sample_01"}')
body=$(echo "$resp" | head -n -1)
code=$(echo "$resp" | tail -n1)
check_status "POST /simulate sample_01" 201 "$code"
echo "$body" | $JQ 2>/dev/null || echo "$body"
EVAL_ID_01=$(echo "$body" | grep -o '"evaluation_request_id":"[^"]*"' | cut -d'"' -f4)
echo "  → Captured eval ID: $EVAL_ID_01"

# ── TEST 4: Simulate sample_02 (banned words → brand mismatch) ──
sep
echo "TEST 4 — Simulate sample_02 (banned words: clickbait, guaranteed)"
resp=$(curl -s -w "\n%{http_code}" -X POST "$API/simulate" \
  -H "Content-Type: application/json" \
  -d '{"sample_job_id": "sample_02"}')
body=$(echo "$resp" | head -n -1)
code=$(echo "$resp" | tail -n1)
check_status "POST /simulate sample_02" 201 "$code"
echo "$body" | $JQ 2>/dev/null || echo "$body"
EVAL_ID_02=$(echo "$body" | grep -o '"evaluation_request_id":"[^"]*"' | cut -d'"' -f4)

# ── TEST 5: Simulate sample_04 (no asset refs → should warn/retry) ──
sep
echo "TEST 5 — Simulate sample_04 (no asset refs)"
resp=$(curl -s -w "\n%{http_code}" -X POST "$API/simulate" \
  -H "Content-Type: application/json" \
  -d '{"sample_job_id": "sample_04"}')
body=$(echo "$resp" | head -n -1)
code=$(echo "$resp" | tail -n1)
check_status "POST /simulate sample_04" 201 "$code"
echo "$body" | $JQ 2>/dev/null || echo "$body"
EVAL_ID_04=$(echo "$body" | grep -o '"evaluation_request_id":"[^"]*"' | cut -d'"' -f4)

# ── TEST 6: Simulate sample_12 (fintechpro + YOLO/moon → escalate) ──
sep
echo "TEST 6 — Simulate sample_12 (fintech brand + banned crypto words)"
resp=$(curl -s -w "\n%{http_code}" -X POST "$API/simulate" \
  -H "Content-Type: application/json" \
  -d '{"sample_job_id": "sample_12"}')
body=$(echo "$resp" | head -n -1)
code=$(echo "$resp" | tail -n1)
check_status "POST /simulate sample_12" 201 "$code"
echo "$body" | $JQ 2>/dev/null || echo "$body"
EVAL_ID_12=$(echo "$body" | grep -o '"evaluation_request_id":"[^"]*"' | cut -d'"' -f4)

# ── TEST 7: GET evaluation detail ──────────────────────────────
sep
echo "TEST 7 — GET evaluation detail for sample_01"
if [ -n "$EVAL_ID_01" ]; then
  resp=$(curl -s -w "\n%{http_code}" "$API/evaluations/$EVAL_ID_01")
  body=$(echo "$resp" | head -n -1)
  code=$(echo "$resp" | tail -n1)
  check_status "GET /evaluations/$EVAL_ID_01" 200 "$code"
  echo "$body" | $JQ 2>/dev/null || echo "$body"
  # Check verdict is present
  VERDICT=$(echo "$body" | grep -o '"verdict":"[^"]*"' | head -1 | cut -d'"' -f4)
  if [ -n "$VERDICT" ]; then ok "Verdict present: $VERDICT"
  else fail "No verdict in response"; fi
else
  fail "No eval ID from TEST 3 — skipping"
fi

# ── TEST 8: List evaluations ───────────────────────────────────
sep
echo "TEST 8 — List all evaluations"
resp=$(curl -s -w "\n%{http_code}" "$API/evaluations?limit=10")
body=$(echo "$resp" | head -n -1)
code=$(echo "$resp" | tail -n1)
check_status "GET /evaluations" 200 "$code"
TOTAL=$(echo "$body" | grep -o '"total":[0-9]*' | cut -d: -f2)
echo "  Total evaluations: $TOTAL"
[ "$TOTAL" -gt 0 ] 2>/dev/null && ok "Has evaluations" || fail "No evaluations found"

# ── TEST 9: Filter evaluations by verdict ──────────────────────
sep
echo "TEST 9 — Filter evaluations by verdict=warn"
resp=$(curl -s -w "\n%{http_code}" "$API/evaluations?verdict=warn")
body=$(echo "$resp" | head -n -1)
code=$(echo "$resp" | tail -n1)
check_status "GET /evaluations?verdict=warn" 200 "$code"
echo "$body" | $JQ 2>/dev/null | head -10 || echo "$body"

# ── TEST 10: Create evaluation via POST /evaluations ───────────
sep
echo "TEST 10 — POST /evaluations (full create)"
resp=$(curl -s -w "\n%{http_code}" -X POST "$API/evaluations" \
  -H "Content-Type: application/json" \
  -d '{
    "job_id": "00000000-0000-0000-0000-000000000099",
    "use_case": "article_to_short_video",
    "provider": "openai",
    "model": "sora-2",
    "input_summary": "Strategic insight article about efficiency in enterprise SaaS growth.",
    "output_asset_refs": ["asset://test_output.mp4"],
    "target_platform": "linkedin",
    "brand_rules": {"tone": "professional", "avoid_words": ["clickbait"]},
    "simulation_mode": true
  }')
body=$(echo "$resp" | head -n -1)
code=$(echo "$resp" | tail -n1)
check_status "POST /evaluations" 201 "$code"
echo "$body" | $JQ 2>/dev/null || echo "$body"
EVAL_ID_NEW=$(echo "$body" | grep -o '"evaluation_request_id":"[^"]*"' | cut -d'"' -f4)

# ── TEST 11: Validation — missing output_asset_refs ────────────
sep
echo "TEST 11 — Validation: missing output_asset_refs (should return 422)"
resp=$(curl -s -w "\n%{http_code}" -X POST "$API/evaluations" \
  -H "Content-Type: application/json" \
  -d '{
    "job_id": "00000000-0000-0000-0000-000000000098",
    "use_case": "article_to_short_video",
    "output_asset_refs": []
  }')
body=$(echo "$resp" | head -n -1)
code=$(echo "$resp" | tail -n1)
check_status "POST /evaluations (empty asset_refs → 422)" 422 "$code"
echo "$body" | $JQ 2>/dev/null | head -15 || echo "$body"

# ── TEST 12: Validation — invalid use_case ─────────────────────
sep
echo "TEST 12 — Validation: invalid use_case (should return 422)"
resp=$(curl -s -w "\n%{http_code}" -X POST "$API/evaluations" \
  -H "Content-Type: application/json" \
  -d '{
    "job_id": "00000000-0000-0000-0000-000000000097",
    "use_case": "totally_invalid_use_case",
    "output_asset_refs": ["asset://test.mp4"]
  }')
body=$(echo "$resp" | head -n -1)
code=$(echo "$resp" | tail -n1)
check_status "POST /evaluations (bad use_case → 422)" 422 "$code"

# ── TEST 13: Human override ────────────────────────────────────
sep
echo "TEST 13 — Human override of a verdict"
if [ -n "$EVAL_ID_NEW" ]; then
  resp=$(curl -s -w "\n%{http_code}" -X POST "$API/evaluations/$EVAL_ID_NEW/override" \
    -H "Content-Type: application/json" \
    -d '{
      "override_verdict": "approve",
      "override_reason": "Reviewed manually — minor issue acceptable for test campaign",
      "reviewer_id": "qa_tester_01"
    }')
  body=$(echo "$resp" | head -n -1)
  code=$(echo "$resp" | tail -n1)
  check_status "POST /evaluations/{id}/override" 200 "$code"
  echo "$body" | $JQ 2>/dev/null || echo "$body"

  # Verify override is stored
  resp2=$(curl -s "$API/evaluations/$EVAL_ID_NEW")
  HAS_OVERRIDE=$(echo "$resp2" | grep -c '"override_verdict"')
  [ "$HAS_OVERRIDE" -gt 0 ] && ok "Override stored and retrievable" || fail "Override not found in GET response"
else
  fail "No eval ID from TEST 10 — skipping override test"
fi

# ── TEST 14: Duplicate override rejected ──────────────────────
sep
echo "TEST 14 — Duplicate override should return 400"
if [ -n "$EVAL_ID_NEW" ]; then
  resp=$(curl -s -w "\n%{http_code}" -X POST "$API/evaluations/$EVAL_ID_NEW/override" \
    -H "Content-Type: application/json" \
    -d '{
      "override_verdict": "reject",
      "override_reason": "Second override attempt — should fail"
    }')
  body=$(echo "$resp" | head -n -1)
  code=$(echo "$resp" | tail -n1)
  check_status "Duplicate override → 400" 400 "$code"
fi

# ── TEST 15: List policies ─────────────────────────────────────
sep
echo "TEST 15 — List policies"
resp=$(curl -s -w "\n%{http_code}" "$API/policies")
body=$(echo "$resp" | head -n -1)
code=$(echo "$resp" | tail -n1)
check_status "GET /policies" 200 "$code"
POLICY_COUNT=$(echo "$body" | grep -o '"use_case"' | wc -l | tr -d ' ')
echo "  Policies found: $POLICY_COUNT"
[ "$POLICY_COUNT" -ge 5 ] 2>/dev/null && ok "All 5 policies seeded" \
  || echo "  ⚠ Warning: expected 5 policies, got $POLICY_COUNT (run the seeder first)"

# ── TEST 16: Stats endpoint ────────────────────────────────────
sep
echo "TEST 16 — Stats / verdict distribution"
resp=$(curl -s -w "\n%{http_code}" "$API/stats")
body=$(echo "$resp" | head -n -1)
code=$(echo "$resp" | tail -n1)
check_status "GET /stats" 200 "$code"
echo "$body" | $JQ 2>/dev/null || echo "$body"

# ── TEST 17: Not found ──────────────────────────────────────────
sep
echo "TEST 17 — 404 for unknown evaluation ID"
resp=$(curl -s -w "\n%{http_code}" "$API/evaluations/00000000-0000-0000-0000-000000000000")
code=$(echo "$resp" | tail -n1)
check_status "GET /evaluations/{unknown-id} → 404" 404 "$code"

# ── TEST 18: Unknown sample job ────────────────────────────────
sep
echo "TEST 18 — 404 for unknown sample job"
resp=$(curl -s -w "\n%{http_code}" -X POST "$API/simulate" \
  -H "Content-Type: application/json" \
  -d '{"sample_job_id": "sample_999"}')
code=$(echo "$resp" | tail -n1)
check_status "POST /simulate {unknown} → 404" 404 "$code"

# ── Summary ───────────────────────────────────────────────────
sep
echo
echo "Test Results: ✅ $PASS passed  ❌ $FAIL failed"
echo
[ "$FAIL" -eq 0 ] && echo "All tests passed! 🎉" || echo "Some tests failed. Check output above."
echo
