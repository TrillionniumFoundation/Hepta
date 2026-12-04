set -euo pipefail
compiler=$(python -B -m tools.hia_cold_compiler --cold-report "$RUNNER_TEMP/hia-cold.json")
test -n "$compiler"
python -B -m tools.build_hia_json_preflight --candidate execution-ledger \
  --compiler "$compiler" --cold-report "$RUNNER_TEMP/hia-cold.json" \
  --output "$RUNNER_TEMP/execution-ledger"
# The ledger qualifies its own explicitly pinned helper bundle.
env -u HEPTA_HIA_SAFE_CORE_X64_DECODE_MANIFEST \
  -u HEPTA_HIA_CNF_MANIFEST \
  python -B -m tests.test_hia_execution_ledger_native "$RUNNER_TEMP/execution-ledger/manifest.json"
