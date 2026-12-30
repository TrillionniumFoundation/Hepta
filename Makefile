PYTHON ?= python3

.PHONY: check source cold
source:
	$(PYTHON) -B tools/generate_hia_language_registry.py --check
	$(PYTHON) -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_language_coverage.SelfhostLanguageSourceTests.test_inventory_matches_supported_features_actual_hia_and_source_closure tests.test_hia_source_suffix.SourceInventoryTests
	$(PYTHON) -B tools/run_hia_unittest_gate.py tests.test_hia_core_emitter_native.CoreEmitterSourceTests.test_complete_original_Emitter_AST_and_constructor_transport tests.test_hia_aarch64_word_memory_fixtures
	$(PYTHON) -B tools/qualify_hia_mcp_author_closure.py --check-contract
	$(PYTHON) -B tools/check_hia_agent_schema_sources.py
	$(PYTHON) -B tools/run_hia_unittest_gate.py tests.test_hia_agent_journal_native.JournalSourceTests.test_source_reproduces_and_original_owner_is_unchanged tests.test_hia_slot_result_native.SlotResultSourceTests.test_complete_original_author_regenerates_checked_in_source
	$(PYTHON) -B tools/check_hia_core_only.py
	$(PYTHON) -B tools/generate_hia_selfhost_contract.py --check
	$(PYTHON) -B -m unittest tests.test_hia_arm64_agent_entry -v
check: source
	$(PYTHON) -B -m unittest tests.test_hia_core_only tests.test_hia_agent_entry tests.test_hia_edit_query tests.test_hia_edit_batch -v
cold:
	$(PYTHON) -B tools/replay_hia_selfhost_cold.py --output $(OUTPUT)

.PHONY: arm64-agent check-arm64-agent
arm64-agent:
	@$(PYTHON) -ISB tools/hia_arm64_agent.py install
check-arm64-agent:
	@$(PYTHON) -ISB tools/hia_arm64_agent.py replay
