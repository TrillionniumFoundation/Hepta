set -euo pipefail
python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_seed_direct_edges tests.test_hia_native_source_manifest \
  tests.test_hia_artifact_page_native_source_profile \
  tests.test_hia_caller_qualifier_source_gate tests.test_hia_service_bootstrap_sources \
  tests.test_hia_agent_proof_source_history \
  2>&1 | tee "$HIA_DERIVATION/direct-edge-source-tests.log"
python -I -B tools/qualify_hia_seed_direct_edges.py \
  --bootstrap "$HIA_DERIVATION/original-roots" \
  --output "$HIA_DERIVATION/direct-edge-native" \
  2>&1 | tee "$HIA_DERIVATION/direct-edge-native.log"
