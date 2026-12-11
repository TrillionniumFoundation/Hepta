"""Select final workflow entrypoints with complete byte-level predecessor replay.

Only named current-source calls and their exact domain assertions change.
Every original workflow byte outside the declared edits, including historical
controls, owner gates, phase/node counts and budgets, remains in place. The
older v1 reader and all of its public history endpoints are unchanged.
"""
from __future__ import annotations
from hashlib import sha1
from pathlib import Path

from tools import hia_native_final_workflow_history as previous

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_native_final_workflow_selection.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PREVIOUS_PIN = (10313, "320fbaece9649e9342449b747ea6c6b73f92954710efacee1897e8d939e7dba9")
SCHEMA = "hepta.hia.native-final-workflow-selection.v1"
PROFILE = "native-proof-retirement-register-source-v1"
OPERATOR_PROFILE = "native-proof-retirement-register-common-operator-source-v1"
require, pin = previous.require, previous.pin

NATIVE = ".github/workflows/hia-native-source-derivation.yml"
CUSTODY = ".github/workflows/hia-release-input-custody.yml"

CURRENT = {'.github/workflows/hia-native-source-derivation.yml': (39680,
                                                        'c585d19dab6d03a33c7ed47e5f536ebcfe2e2d41dcc17506fbf43c98aa6579ed'),
 '.github/workflows/hia-release-input-custody.yml': (18099,
                                                     '2618b34bc1da9b6c6274c25e1b314ac8655e4b18989a7ba1bf122de2fcaad93b')}

WATCHES=(
 'tools/hia_native_final_workflow_history.py',
 'tools/hia_native_final_workflow_selection.py',
 'tests/fixtures/hia_native_final_workflow_history_v1.json',
 'tests/hia_native_final_service_capture_scope.py',
 'tests/test_hia_native_final_service_source_capture.py',
 'tests/test_hia_native_final_service_capture_scope.py',
 'tests/test_hia_native_final_workflow_selection.py',
 'tools/hia_native_final_source_profile.py',
 'tools/hia_native_final_native_prepare.py',
 'tools/hia_native_final_policy_prepare.py',
 'tools/hia_native_final_source_derivation.py',
 'tools/hia_native_final_source_history.py',
 'tools/author_hia_native_final_distribution_frontend.py',
 'tools/export_hia_native_final_bootstrap.py',
 'docs/HIA_NATIVE_SOURCE_COMPOSITION.json',
 'docs/HIA_CORE_NATIVE_RETIREMENT.json',
)
watchblock=''.join("      - '"+name+"'\n" for name in WATCHES)
CHANGES={NATIVE:[],CUSTODY:[]}
for name,count in ((NATIVE,1),(CUSTODY,2)):
 anchor="      - '"+name+"'\n"
 CHANGES[name].append((anchor,anchor+watchblock,count))
CHANGES[CUSTODY]+=[
 ("      HIA_SOURCE_AUTHORITY_PROFILE: 'inline-read-guarded-word-c2-service-1911'\n",
  "      HIA_SOURCE_AUTHORITY_PROFILE: '"+PROFILE+"'\n",1),
 ('            tests.test_hia_service_source_capture \\\n',
  '            tests.test_hia_native_final_service_source_capture \\\n'
  '            tests.test_hia_native_final_service_capture_scope \\\n'
  '            tests.test_hia_native_final_workflow_selection \\\n',1),
 ('              selected_authority_paths as selected_service_authority_paths)\n',
  '              selected_authority_paths as selected_service_authority_paths)\n'
  '          from tools.hia_native_final_source_derivation import (\n'
  '              PROFILE as FINAL_AUTHORITY_PROFILE,\n'
  '              selected_authority_paths as selected_final_authority_paths)\n',1),
 ('          if authority_profile == SERVICE_AUTHORITY_PROFILE:\n',
  '          if authority_profile == FINAL_AUTHORITY_PROFILE:\n'
  '              authority_paths = selected_final_authority_paths(authority_raw, authority_profile)\n'
  "              assert source_domain(contract) == 'native' and set(sources) == set(authority_paths)\n"
  '          elif authority_profile == SERVICE_AUTHORITY_PROFILE:\n',1),
]
CHANGES[NATIVE]+=[
 ('      - name: Capture the complete committed source inputs before preparation\n',
  '      - name: Check complete final workflow and retained capture source selections\n'
  '        id: final_source_selection\n'
  '        shell: bash\n'
  '        run: |\n'
  '          set -euo pipefail\n'
  '          python -B tools/run_hia_unittest_gate.py \\\n'
  '            tests.test_hia_native_final_workflow_selection \\\n'
  '            tests.test_hia_native_final_service_capture_scope \\\n'
  '            2>&1 | tee "$HIA_DERIVATION/final-source-selection.log"\n'
  '          git diff --exit-code\n'
  '      - name: Capture the complete committed source inputs before preparation\n',1),
 ('python -I -B tools/hia_current_source_derivation.py capture-inputs ',
  'python -I -B tools/hia_native_final_source_derivation.py capture-inputs ',1),
 ('--authority-profile current-package-rank-status-1912-v1 ',
  '--authority-profile '+PROFILE+' ',2),
 ('python -I -B tools/hia_background_bridge_native_prepare.py --background-bridge-profile background-full-u64-error-length-v1 ',
  'python -I -B tools/hia_native_final_native_prepare.py --background-bridge-profile background-full-u64-error-length-v1 ',1),
 ('            --native-source-profile current-package-rank-status-1912-v1 \\\n',
  '            --native-source-profile '+PROFILE+' \\\n'
  '            --common-operator-profile '+OPERATOR_PROFILE+' \\\n',1),
 ('from tools.hia_background_bridge_source_derivation import validate_preparation_selection',
  'from tools.hia_native_final_source_derivation import validate_preparation_selection',2),
 ("          assert prep['passed'] and not prep['changed_sources'] and prep['source_count'] == 1912\n",
  "          assert prep['passed'] and not prep['changed_sources'] and prep['source_count'] == 1878\n",1),
 ("          assert captured_profile == {'name': 'current-package-rank-status-1912-v1', 'paths': 1912,\n"
  "          'complete_authority': {'bytes': 115217, 'sha256': '9c91ed2a76c82c997815ff449ad5e5a47f5cc1806ecff1e549027675b6d2809f'}}\n",
  "          assert captured_profile == {'name': '"+PROFILE+"', 'paths': 1878,\n"
  "          'complete_authority': {'bytes': 112859, 'sha256': 'f9ee94c7937c40ef68aacac70bcebd9a799ea920e22d99f90fced558f2d380ec'}}\n",1),
 ('python -I -B tools/hia_generation_source_derivation.py capture-products ',
  'python -I -B tools/hia_native_final_source_derivation.py capture-products ',1),
 ('python -I -B tools/author_hia_native_distribution_frontend.py ',
  'python -I -B tools/author_hia_native_final_distribution_frontend.py ',1),
 ('python -I -B tools/export_hia_borrowed_u64_bootstrap.py ',
  'python -I -B tools/export_hia_native_final_bootstrap.py ',1),
]

def checked_previous():
    require((ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            "executing final workflow selector differs")
    require(pin(Path(previous.__file__).read_bytes()) == PREVIOUS_PIN,
            "complete intermediate workflow history reader differs")
    previous.load_relation()
    require(set(CURRENT) == set(CHANGES) == set(previous.CURRENT),
            "complete two-workflow selection domain differs")


def choose_workflow(name, raw):
    """Apply only enumerated edits to the exact complete 66217 predecessor."""
    checked_previous()
    require(name in CURRENT and pin(raw) == previous.CURRENT[name],
            "complete final workflow predecessor differs")
    selected = raw
    for old, new, count in CHANGES[name]:
        old, new = old.encode(), new.encode()
        require(selected.count(old) == count, "final workflow selection anchor differs")
        selected = selected.replace(old, new)
    require(pin(selected) == CURRENT[name], "complete selected workflow endpoint differs")
    restored = selected
    for old, new, count in reversed(CHANGES[name]):
        old, new = old.encode(), new.encode()
        require(restored.count(new) == count, "final workflow inverse anchor differs")
        restored = restored.replace(new, old)
    require(restored == raw, "complete final workflow inverse differs")
    return selected


def workflow_predecessor(name, raw=None):
    """Return historical 66217 bytes; physical files are never replaced."""
    checked_previous()
    require(name in CURRENT, "registered complete final workflow required")
    raw = (ROOT / name).read_bytes() if raw is None else raw
    require(pin(raw) == CURRENT[name], "complete final workflow physical endpoint differs")
    before = raw
    for old, new, count in reversed(CHANGES[name]):
        old, new = old.encode(), new.encode()
        require(before.count(new) == count, "complete final workflow inverse anchor differs")
        before = before.replace(new, old)
    require(pin(before) == previous.CURRENT[name] and choose_workflow(name, before) == raw,
            "whole final workflow predecessor or forward replay differs")
    previous.workflow_versions(name, before)
    return before


def service_workflow(name, raw=None):
    return previous.service_workflow(name, workflow_predecessor(name, raw))


def service_predecessor(name, raw=None):
    return previous.workflow_predecessor(name, workflow_predecessor(name, raw))


def observation():
    files = {}
    for name in CURRENT:
        raw = (ROOT / name).read_bytes()
        before = workflow_predecessor(name, raw)
        versions = previous.workflow_versions(name, before)
        files[name] = {
            "physical": previous.mapping_pin(raw),
            "physical_git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(),
            "retained_public_versions": [identity for identity, _ in versions],
            "immediate_predecessor": previous.mapping_pin(before),
            "service_endpoint": previous.mapping_pin(service_workflow(name, raw)),
            "complete_inverse_and_forward_replay_verified": True,
        }
    return {"schema": SCHEMA, "authority_profile": PROFILE, "files": files,
            **{name: False for name in previous.FALSE_FIELDS}}
