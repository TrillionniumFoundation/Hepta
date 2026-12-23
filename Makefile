PYTHON ?= python3
unexport HIA_REVIEWED_RUNTIME_CHECKOUT

.PHONY: check source cold regenerate-contracts
source:
	$(PYTHON) -B tools/generate_hia_language_registry.py --check
	$(PYTHON) -B tools/check_hia_catalog_generated_sources.py
	$(PYTHON) -B tools/qualify_hia_mcp_author_closure.py --check-contract
	$(PYTHON) -B tools/check_hia_agent_schema_sources.py
	$(PYTHON) -B tools/run_hia_unittest_gate.py tests.test_hia_agent_journal_native.JournalSourceTests.test_source_reproduces_and_original_owner_is_unchanged tests.test_hia_slot_result_native.SlotResultSourceTests.test_complete_original_author_regenerates_checked_in_source
	$(PYTHON) -B tools/check_hia_core_only.py
	$(PYTHON) -B tools/generate_hia_selfhost_contract.py --check
check: source
	$(PYTHON) -B -m unittest tests.test_hia_core_only tests.test_hia_agent_entry tests.test_hia_edit_query tests.test_hia_edit_batch -v
cold:
	$(PYTHON) -B tools/replay_hia_selfhost_cold.py --output $(OUTPUT)

# Refresh all catalog-derived contracts before the read-only source gates.
regenerate-contracts:
	$(if $(HIA_REVIEWED_RUNTIME_CHECKOUT),,$(error set HIA_REVIEWED_RUNTIME_CHECKOUT to the reviewed Runtime checkout))
	$(PYTHON) -B -c 'from hashlib import sha256; import subprocess, sys; p = sys.argv[1]; c = "02c390876d4681ddfb90bb9dd6269bbf4e6f6419"; h = subprocess.check_output(["git", "-C", p, "rev-parse", "HEAD"], text=True, timeout=10).strip(); raw = subprocess.check_output(["git", "-C", p, "show", c + ":deploy/mcp_tool_contract.py"], timeout=10); sys.exit(0 if h == c and sha256(raw).hexdigest() == "e2b29f987d3aaa863d7bf6879d0d6a835a807c133c5c355b6a4e69bce9c3e216" else "reviewed Runtime catalog checker identity differs")' "$(HIA_REVIEWED_RUNTIME_CHECKOUT)"
	$(PYTHON) -B tools/generate_hia_agent_native_contract.py --runtime-checkout "$(HIA_REVIEWED_RUNTIME_CHECKOUT)"
	$(PYTHON) -B tools/generate_hia_language_registry.py
	$(PYTHON) -B -m tools.generate_hia_agent_schema
	$(PYTHON) -B -m tools.generate_hia_agent_journal
	$(PYTHON) -B -m tools.generate_hia_slot_result
	$(PYTHON) -B -m tools.generate_hia_agent_describe
	$(PYTHON) -B -m tools.generate_hia_mcp_input_diagnostic
	$(PYTHON) -B -m tools.generate_hia_mcp_service bootstrap
	$(PYTHON) -B tools/qualify_hia_mcp_author_closure.py --update-contract
	$(PYTHON) -B tools/generate_hia_selfhost_contract.py
	$(MAKE) source PYTHON="$(PYTHON)"
