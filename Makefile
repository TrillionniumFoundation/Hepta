PYTHON ?= python3

.PHONY: check source cold
source:
	$(PYTHON) -B experiments/hia_selected_plan_native_resource_20261224/generate_segmented_native_resource.py docs/HIA_SELECTED_MACHINE_PLAN_SOURCE_PROFILES.json experiments/hia_selected_plan_native_resource_20261224/selected_plan_native_resource_segmented.hepta --check
	$(PYTHON) -B tools/generate_hia_selected_machine_plan_profiles.py --check
	$(PYTHON) -B tools/generate_hia_language_registry.py --check
	$(PYTHON) -B tools/qualify_hia_mcp_author_closure.py --check-contract
	$(PYTHON) -B tools/check_hia_agent_schema_sources.py
	$(PYTHON) -B tools/run_hia_unittest_gate.py tests.test_hia_agent_journal_native.JournalSourceTests.test_source_reproduces_and_original_owner_is_unchanged tests.test_hia_slot_result_native.SlotResultSourceTests.test_complete_original_author_regenerates_checked_in_source
	$(PYTHON) -B tools/check_hia_core_only.py
	$(PYTHON) -B tools/generate_hia_selfhost_contract.py --check
check: source
	$(PYTHON) -B -m unittest tests.test_hia_core_only tests.test_hia_agent_entry tests.test_hia_edit_query tests.test_hia_edit_batch -v
cold:
	$(PYTHON) -B tools/replay_hia_selfhost_cold.py --output $(OUTPUT)
