PYTHON ?= python3

.PHONY: check source cold refresh-source
source:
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
# Regenerate all derived identities before checking them. Normal checks stay read-only.
refresh-source:
	$(PYTHON) -B tools/generate_hia_language_registry.py
	$(PYTHON) -B tools/qualify_hia_mcp_author_closure.py --update-contract
	$(PYTHON) -B tools/generate_hia_selfhost_contract.py
	$(MAKE) source
