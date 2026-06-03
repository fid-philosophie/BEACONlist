#!/bin/sh
# entrypoint.sh – runs the BEACONlist pipeline end-to-end
#
# All three scripts resolve paths from their own __file__, anchored at /app.
# Intermediate data lands in /app/data/{scraped,refined}.
# The final public output is written to /app/latest/BEACONlist.json, then
# mirrored into /data/latest/ so it survives container teardown.
#
# Environment variables (set in docker-compose.yml or passed via -e):
#   BEACON_MAX_WORKERS  – parallel workers for URL checks (default: 12)
#   BEACON_TIMEOUT      – per-request timeout in seconds (default: 8)
#   HTTP_PROXY / HTTPS_PROXY / NO_PROXY – forwarded to requests automatically
#
# Exit codes are propagated: any failing step aborts the pipeline.

set -e

echo "=== BEACONlist pipeline starting ==="
echo "    $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
echo "    MAX_WORKERS=${BEACON_MAX_WORKERS:-12}  TIMEOUT=${BEACON_TIMEOUT:-8}"
echo ""

# ── Step 1: scrape Wikipedia ──────────────────────────────────────────────────
echo "--- Step 1/3: makeBEACONlist.py (scrape + live-check BEACONs) ---"
python src/makeBEACONlist.py

# ── Step 2: refine ────────────────────────────────────────────────────────────
echo ""
echo "--- Step 2/3: refineBEACONlist.py (extract header fields, resolve examples) ---"
python src/refineBEACONlist.py

# ── Step 3: publish to latest/ ───────────────────────────────────────────────
echo ""
echo "--- Step 3/3: latestBEACONlist.py (anonymise + write latest/BEACONlist.json) ---"
python src/latestBEACONlist.py

# ── Copy output to mounted volume ─────────────────────────────────────────────
echo ""
echo "--- Copying output to /data ---"
mkdir -p /data/latest /data/scraped /data/refined

# Primary output consumed by BEACONaggregator
cp /app/latest/BEACONlist.json /data/latest/BEACONlist.json

# Intermediate files (optional, useful for debugging / archiving)
cp /app/data/scraped/*.json /data/scraped/ 2>/dev/null || true
cp /app/data/refined/*.json /data/refined/ 2>/dev/null || true

echo ""
echo "=== Done. Output: /data/latest/BEACONlist.json ==="
