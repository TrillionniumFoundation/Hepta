set -euo pipefail
python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_additive_caller_source_admission \
  tests.test_hia_additive_caller_gate_history \
  tests.test_hia_service_bootstrap_sources \
  tests.test_hia_agent_deadline_fixture_source_history \
  tests.test_hia_merge_source_history \
  tests.test_hia_service_bootstrap_caller_admission \
  tests.test_hia_service_bootstrap_caller_readback \
  tests.test_hia_service_bootstrap_journal_preparation \
  tests.test_hia_retained_caller_source_fixture \
  tests.test_hia_retained_control_reader_successor \
  tests.test_hia_retained_solver_contract_data \
  tests.test_hia_retained_metadata_data \
  tests.test_hia_retained_installed_proof_source \
  tests.test_hia_agent_installed_resources.AgentInstalledResourceSourceTests \
  tests.test_hia_cold_journal_raw_bypass \
  tests.test_hia_cold_codec_word_reductions \
  tests.test_hia_cold_lz_dictionary \
  tests.test_hia_worker_prepare_component.WorkerPrepareComponentAdmissionTests \
  tests.test_hia_current_caller_physical_inventory \
  2>&1 | tee "$RUNNER_TEMP/hia-current-caller-sources.log"
