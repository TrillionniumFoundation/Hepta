"""Select current CI callers while preserving complete historical workflow data.

The final-source v1 selector remains unchanged. This explicit successor only
routes its old fixed-domain controls to named physical fixtures and registers
the current catalog consumer. Native preparation, owner gates and budgets are
inherited byte for byte. Historical results grant no current native status.
"""
from __future__ import annotations

from pathlib import Path

from tools import hia_native_final_workflow_selection as previous

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_native_integrated_workflow_selection.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PREVIOUS_PIN = (9815, "1b95f53618fa1de516582a34bd534cd94ac96f497d8baea579fe89545c277831")
NATIVE, CUSTODY = previous.NATIVE, previous.CUSTODY
require, pin = previous.require, previous.pin
WATCHES = (
    SELF,
    "tools/qualify_hia_native_final_retained_controls.py",
    "tests/test_hia_native_integrated_workflow_selection.py",
    "tests/test_hia_native_final_retained_controls.py",
    "tests/hia_native_final_current_profile_fixture.py",
    "tests/test_hia_native_final_retained_current_profile.py",
    "tools/hia_native_retired_fixture_sources.py",
    "tests/fixtures/hia_native_retired_sources_v1.json",
    "tools/hia_current_phase_catalog_successor.py",
    "tools/generate_hia_current_phase_catalog_successor.py",
    "tests/test_hia_current_phase_catalog_successor.py",
    "tests/fixtures/hia_current_phase_catalog_successor*",
    "tests/fixtures/hia_current_phase_catalog_reader_90b0.py.txt",
    "docs/HIA_CURRENT_PHASE_CATALOG_CONSUMER.md",
    "tools/hia_borrowed_u64_operator_profile.py",
)


def changes(name):
    require(name in previous.CURRENT, "registered complete workflow required")
    anchor = "      - 'tools/hia_native_final_workflow_selection.py'\n"
    watches = "".join("      - '" + value + "'\n" for value in WATCHES)
    selected = [(anchor, anchor + watches, 1 if name == NATIVE else 2),
                ("            tests.test_hia_native_final_workflow_selection \\\n",
                 "            tests.test_hia_native_integrated_workflow_selection \\\n", 1)]
    if name == NATIVE:
        selected.extend((
            ('            2>&1 | tee "$HIA_DERIVATION/final-source-selection.log"\n',
             '            2>&1 | tee "$HIA_DERIVATION/final-source-selection.log"\n'
             '          python -I -B tools/qualify_hia_native_final_retained_controls.py workflow \\\n'
             '            --source "$GITHUB_WORKSPACE" --output "$HIA_DERIVATION/final-workflow-predecessor-controls" \\\n'
             '            2>&1 | tee "$HIA_DERIVATION/final-workflow-predecessor-controls.log"\n', 1),
            ('tests.test_hia_background_bridge_generation_derivation tests.test_hia_background_bridge_generation_controls tests.test_hia_background_bridge_successor',
             'tests.test_hia_native_final_retained_controls', 1),
            ('tests.test_hia_current_native_source_profile',
             'tests.test_hia_native_final_retained_current_profile', 1),
            ('            tests.test_hia_cold_catalog_consumers \\\n',
             '            tests.test_hia_cold_catalog_consumers tests.test_hia_current_phase_catalog_successor \\\n', 1),
            ('          python -I -B tools/qualify_hia_background_bridge_generation_controls.py --source ',
             '          python -I -B tools/qualify_hia_native_final_retained_controls.py bridge-source \\\n'
             '            --source "$GITHUB_WORKSPACE" --output "$HIA_DERIVATION/bridge-source-predecessor-controls" \\\n'
             '            2>&1 | tee "$HIA_DERIVATION/bridge-source-predecessor-controls.log"\n'
             '          python -I -B tools/qualify_hia_native_final_retained_controls.py bridge-generation --source ', 1),
            ('python -I -B tools/hia_generation_source_derivation.py retained-controls ',
             'python -I -B tools/qualify_hia_native_final_retained_controls.py generation-predecessor ', 1),
            ('python -I -B tools/qualify_hia_generation_source_derivation.py ',
             'python -I -B tools/qualify_hia_native_final_retained_controls.py source-predecessor ', 1),
        ))
    else:
        selected.extend((
            ('            tests.test_hia_exec_release_cold_inputs \\\n',
             '            tests.test_hia_exec_release_cold_inputs \\\n'
             '            tests.test_hia_cold_catalog_consumers tests.test_hia_current_phase_catalog_successor \\\n', 1),
            ('          python -B - <<\'PY\'\n',
             '          python -I -B tools/qualify_hia_native_final_retained_controls.py workflow \\\n'
             '            --source "$GITHUB_WORKSPACE" --output "$RUNNER_TEMP/hia-final-workflow-predecessor-controls"\n'
             '          python -B - <<\'PY\'\n', 1),
        ))
    return tuple((old.encode(), new.encode(), count) for old, new, count in selected)


def choose_workflow(name, before):
    require((ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            "executing integrated workflow selector differs")
    require(pin(Path(previous.__file__).read_bytes()) == PREVIOUS_PIN,
            "complete original final workflow selector differs")
    require(type(before) is bytes and pin(before) == previous.CURRENT[name],
            "complete final v1 workflow predecessor differs")
    previous.workflow_predecessor(name, before)
    result = before
    for old, new, count in changes(name):
        require(result.count(old) == count, "integrated workflow selection anchor differs")
        result = result.replace(old, new)
    restored = result
    for old, new, count in reversed(changes(name)):
        require(restored.count(new) == count, "integrated workflow inverse anchor differs")
        restored = restored.replace(new, old)
    require(restored == before, "whole integrated workflow inverse differs")
    return result


def predecessor(name, raw):
    """Recover the exact original v1 YAML as historical data, never a capture."""
    require(name in previous.CURRENT and type(raw) is bytes,
            "registered complete integrated workflow bytes required")
    before = raw
    for old, new, count in reversed(changes(name)):
        require(before.count(new) == count, "integrated workflow predecessor anchor differs")
        before = before.replace(new, old)
    require(pin(before) == previous.CURRENT[name] and choose_workflow(name, before) == raw,
            "complete integrated workflow predecessor or replay differs")
    return before


def observation(read=None):
    read = (lambda name: (ROOT / name).read_bytes()) if read is None else read
    require(read(SELF) == EXECUTED_SOURCE, "physical integrated workflow reader differs")
    files = {}
    for name in previous.CURRENT:
        raw = read(name)
        before = predecessor(name, raw)
        public = previous.workflow_predecessor(name, before)
        versions = previous.previous.workflow_versions(name, public)
        files[name] = {"physical": previous.previous.mapping_pin(raw),
                       "final_v1_fixture": previous.previous.mapping_pin(before),
                       "retained_public_versions": [identity for identity, _ in versions],
                       "complete_inverse_and_forward_replay_verified": True}
    return {"schema": "hepta.hia.integrated-workflow-selection.v1", "files": files,
            "physical_capture_rewritten": False, "native_execution_claimed": False,
            "historical_qualification_transferred": False, "whole_cold_qualified": False,
            "whole_native_delivery_qualified": False}
