"""Complete original caller modules under explicit bootstrap selection.

Existing inputs, clear-environment scopes, subprocess bundles and method
budgets are unchanged. A selected route cannot invoke a retained original.
An explicitly unselected scope remains observable and is reported separately;
this command does not enlarge an old administrator bundle.
"""
from __future__ import annotations
import argparse
from collections import Counter
from contextlib import ExitStack
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
import time
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
if __package__ in (None,''):sys.path.insert(0,str(ROOT))
FIXTURE='tests/fixtures/hia_service_bootstrap_original_r12/caller-scopes.json'
FIXTURE_SHA256='b8056f8c056409952ff219d4e1b789d40d754de4718023c9fcb467c02c893af4'
CLOSED_ADMINISTRATOR_IDS={
    'context':('tests.test_hia_service_context_native.ServiceContextNativeTests.test_all_four_actual_public_routes_use_native_with_references_poisoned',),
}

def canonical(value):
    return json.dumps(value,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode()

_DIAGNOSTICS_SOURCE = 'tests/hia_caller_diagnostics_admission.py'
_DIAGNOSTICS_SOURCE_PIN = {
    'bytes': 5185,
    'sha256': '9e11b98d395229bcb38f0b36094da8bffb37e694ba1ad4afdfa998a8392dd578',
}
_DIAGNOSTICS_FIXTURE = 'tests/fixtures/caller_deadline_diagnostics_v1.json'
_DIAGNOSTICS_FIXTURE_PIN = {
    'bytes': 3545,
    'sha256': '53aff1f370ac337d6246a0179f8b6d5c346fcc44ffd7f2187c515c95c663f97c',
}
_DIAGNOSTICS_CALLER = 'tests/test_hia_agent_native_tools.py'
_JOURNAL_CALLER = 'tests/test_hia_agent_journal_native.py'
_JOURNAL_HELPER = 'tests/hia_journal_installed_preparation.py'
_JOURNAL_HELPER_PIN = {
    'bytes': 15935,
    'sha256': '8938ae45ca0342ab5b67dd2eabb615d4b39d7e55b554513b5aa39a7463e59797',
}
_JOURNAL_FIXTURE = 'tests/fixtures/journal_installed_preparation_v2.json'
_JOURNAL_FIXTURE_PIN = {
    'bytes': 14729,
    'sha256': '81914ecb2bef21e9c641282dc8530158146ecadd4b86e8e4e6b3f83e71b73e7b',
}
_JOURNAL_ARCHIVE = 'tests/fixtures/journal_installed_preparation_v1.py.txt'
_JOURNAL_ORIGINAL = {
    'bytes': 48482,
    'sha256': 'a0a6e63291eb76ee84787b432c56eaa32bd1181b762f9593532c059d4a665077',
}
_JOURNAL_CURRENT = {
    'bytes': 48798,
    'sha256': '7d5cebde72523ade809346a30916a48611e18a157230b4f2f6129c0d16b8715c',
}


def _source_pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


_PROOF_CALLER = "tests/test_hia_agent_native_proof_contract.py"
_PROOF_HISTORY = "tools/hia_agent_proof_source_history.py"
_PROOF_HISTORY_PIN = {"bytes": 4000,
    "sha256": "96cbd4f82fd93212e7dd726aaecb575c0390b4223b2a86e8cefc9b6ede5f92b7"}
_PROOF_CURRENT = {"bytes": 25975,
    "sha256": "b11263806603e5c3c28c14f2ff5a3633bdf18405444744cdac99d2c013936bcb"}

_DEADLINE_CALLER = "tests/test_hia_agent_native_tools.py"
_DEADLINE_CURRENT = {"bytes": 57234,
    "sha256": "fb115d1cd664cbecf0825591b487895b51ae7022e00d409fd5f5752a1c477769"}
_DEADLINE_HISTORY = "tools/hia_agent_deadline_source_history.py"
_DEADLINE_HISTORY_PIN = {"bytes": 13604,
    "sha256": "f2ba8868d80e0902842965eb0b1cf376f0253e460e223df80a22ae8f99637cf8"}
_DEADLINE_FIXTURE_CURRENT = {"bytes": 57719,
    "sha256": "dc45d1f6f0ab0106b1fbcf01bd8d5165cac4be07cfaf157099f0a261105f19eb"}
_DEADLINE_FIXTURE_HISTORY = "tools/hia_agent_deadline_fixture_source_history.py"
_DEADLINE_FIXTURE_HISTORY_PIN = {"bytes": 4697,
    "sha256": "dca374a29554acfa0fd3768c43771fc1acfd4716a212bca39e8c699015efb9f5"}


_SCOPED_HISTORY = 'tools/hia_scoped_caller_source_history.py'
_SCOPED_HISTORY_PIN = {"bytes":7154,"sha256":"608b2a291cfe41d5314d15da320d835c03ee5453b9987e76d383a80ce94fe773"}
_SCOPED_SOURCE_DIGESTS = {
    'tests/test_hia_agent_native_tools.py': {
        '64462e8735d8be3838396808dc05391e4437b2dba093fcc265468df6abb4cb70',
        '9af14ac9dc15cafcd60be2c4e8690fafa778b41bc66c73379e9490ac67376fc2'},
    'tests/test_hia_agent_native_machine_validation.py': {
        '0c03b958462d2d2b8f7304b52bf419a9832037c3db4e51fa940053176fad0cbb'},
    'tests/test_hia_agent_native_proof_contract.py': {
        'cb958dfdac9ae83b421a55c34109247dbda64af85171525969da55ad3a6d1f03'},
    'tests/test_hia_agent_journal_native.py': {
        '97dec702780d755cc5c2ffa59e5a798c98dc48a17735f9b8983bfdb610d2f263'},
    'tests/test_hia_service_context_native.py': {
        '94bba1ba99cfeb29baa9eb34072514803af288a11d964f950c46bea431e92c1b'},
}


def _review_scoped_caller(root, capture, name, raw, expected):
    if sha256(raw).hexdigest() not in _SCOPED_SOURCE_DIGESTS.get(name, set()):
        return raw, None
    helper = capture(_SCOPED_HISTORY)
    if {'bytes': len(helper), 'sha256': sha256(helper).hexdigest()} != _SCOPED_HISTORY_PIN:
        raise ValueError('scoped caller complete source-history helper changed')
    from tools import hia_scoped_caller_source_history as history
    if Path(history.__file__).read_bytes() != helper:
        raise ValueError('scoped caller imported another source-history helper')
    saved = {name: raw, _SCOPED_HISTORY: helper}
    def take(path):
        relative = Path(path).relative_to(root).as_posix()
        if relative not in saved:
            saved[relative] = capture(relative)
        elif capture(relative) != saved[relative]:
            raise ValueError('scoped caller selected source view changed between layers')
        return saved[relative]
    return history.predecessor(root, name, raw, expected, take=take)


# The complete current Journal source is a separate, reviewed physical domain.
# Its predecessor remains data for the unchanged original cold caller reader.
_CURRENT_JOURNAL_CALLER_SOURCE = {
    'bytes': 49278,
    'sha256': 'ddbde0d7acad16eb5b5229078dafe53e93cc527377de95951f047f27a9c32d64',
}
_JOURNAL_CALLER_VIEW_SOURCE = 'tools/hia_caller_view_source_history.py'
_JOURNAL_CALLER_VIEW_PIN = {
    'bytes': 12966,
    'sha256': 'b3d3046167f13d7a5a61e07c64b7159f2c670beabf4ef5141e1997f087da59e5',
}


def admit_original_scope(root, scope_name):
    """Read one complete fixed scope and its exact reviewed source successors.

    The reconstructed historical test is data only. The caller still loads the
    complete current modules, and the original ordered IDs and budgets remain
    authoritative. Every consumed input is reread before admission returns.
    """
    if type(scope_name) is not str or scope_name not in ('ordinary', 'journal', 'context'):
        raise ValueError('unknown original bootstrap caller scope')
    root = Path(root)
    captured = {}

    def capture(name):
        raw = (root / name).read_bytes()
        if name in captured and captured[name] != raw:
            raise ValueError('bootstrap caller source changed between captures: ' + name)
        captured[name] = raw
        return raw

    def capture_path(path):
        name = Path(path).relative_to(root).as_posix()
        if name not in captured:
            return capture(name)
        observed = (root / name).read_bytes()
        if observed != captured[name]:
            raise ValueError('bootstrap physical history input changed between layers')
        return observed

    frozen = capture(FIXTURE)
    if sha256(frozen).hexdigest() != FIXTURE_SHA256:
        raise ValueError('caller scope bytes differ')
    scope = json.loads(frozen)['scopes'][scope_name]
    from tests.hia_bootstrap_caller_predecessors import bootstrap_caller_predecessor

    from tools import hia_native_cold_caller_history as native_history
    cold_histories = []
    journal_histories, journal_cold_histories, journal_successors = [], [], {}
    cold_adjustments = {}
    adjustments = {}
    journal_adjustments = {}
    predecessors = {}
    for name, expected in scope['files'].items():
        physical = capture(name)
        selected, selected_take, cold_history = physical, capture_path, None
        journal_history = None
        proof_projection = None
        deadline_projection = None
        deadline_fixture_projection = None
        deadline_selected = physical
        if name == _DEADLINE_CALLER and _source_pin(physical) == _DEADLINE_FIXTURE_CURRENT:
            fixture_helper = capture(_DEADLINE_FIXTURE_HISTORY)
            if _source_pin(fixture_helper) != _DEADLINE_FIXTURE_HISTORY_PIN:
                raise ValueError("bootstrap deadline fixture complete source relation changed")
            from tools import hia_agent_deadline_fixture_source_history as fixture_history
            fixture_history.verify_executed_source(fixture_helper)
            deadline_selected, deadline_fixture_projection = fixture_history.predecessor(physical)
            deadline_fixture_projection = {
                "reader": {"path": _DEADLINE_FIXTURE_HISTORY, **_source_pin(fixture_helper)},
                **deadline_fixture_projection,
            }
        if name == _DEADLINE_CALLER and _source_pin(deadline_selected) == _DEADLINE_CURRENT:
            helper = capture(_DEADLINE_HISTORY)
            if _source_pin(helper) != _DEADLINE_HISTORY_PIN:
                raise ValueError("bootstrap deadline caller complete source relation changed")
            from tools import hia_agent_deadline_source_history as deadline_history
            deadline_history.verify_executed_source(helper)
            selected, deadline_projection = deadline_history.predecessor(deadline_selected)
            deadline_projection = {
                "reader": {"path": _DEADLINE_HISTORY, **_source_pin(helper)},
                **deadline_projection,
            }
            if deadline_fixture_projection is not None:
                deadline_projection["fixture_successor"] = deadline_fixture_projection
            def deadline_take(path, *, caller=name, current=physical, prior=selected):
                observed = capture_path(path)
                if Path(path).relative_to(root).as_posix() == caller:
                    if observed != current:
                        raise ValueError("bootstrap deadline caller changed between source layers")
                    return prior
                return observed
            selected_take = deadline_take
        if name == _PROOF_CALLER and _source_pin(physical) == _PROOF_CURRENT:
            helper = capture(_PROOF_HISTORY)
            if _source_pin(helper) != _PROOF_HISTORY_PIN:
                raise ValueError("bootstrap proof caller complete source relation changed")
            from tools import hia_agent_proof_source_history as proof_history
            proof_history.verify_executed_source(helper)
            selected, proof_projection = proof_history.predecessor(physical)
            proof_projection = {
                "reader": {"path": _PROOF_HISTORY, **_source_pin(helper)},
                **proof_projection,
            }
            def proof_take(path, *, caller=name, current=physical, prior=selected):
                observed = capture_path(path)
                if Path(path).relative_to(root).as_posix() == caller:
                    if observed != current:
                        raise ValueError("bootstrap proof caller changed between source layers")
                    return prior
                return observed
            selected_take = proof_take
        if name == _JOURNAL_CALLER and _source_pin(physical) == _CURRENT_JOURNAL_CALLER_SOURCE:
            caller_bytes = capture(_JOURNAL_CALLER_VIEW_SOURCE)
            if _source_pin(caller_bytes) != _JOURNAL_CALLER_VIEW_PIN:
                raise ValueError('bootstrap Journal caller-view source reader differs')
            from tools import hia_caller_view_source_history as caller_view
            if Path(caller_view.__file__).read_bytes() != caller_bytes:
                raise ValueError('bootstrap Journal imported another caller-view reader')
            previous, journal_history = caller_view.prepare(
                root, {name: physical}, take=capture_path)
            if journal_history is None or journal_history.get('_journal_successor') is not True:
                raise ValueError('bootstrap Journal current caller source relation is absent')
            selected, selected_take = previous[name], journal_history['prior_take']
            journal_histories.append(journal_history)
        cold_input, cold_take = selected, selected_take
        if _source_pin(selected) == native_history.KNOWN_CURRENT.get(name):
            projected, cold_history = native_history.prepare(
                root, {name: selected}, take=selected_take)
            selected, selected_take = projected[name], cold_history['prior_take']
            if journal_history is None:
                cold_histories.append(cold_history)
            else:
                journal_cold_histories.append(cold_history)
        if journal_history is not None:
            if cold_history is None:
                raise ValueError('bootstrap Journal successor lost its original cold caller relation')
            journal_successors[name] = {
                'physical_current': _source_pin(physical),
                'declared_prior_input': _source_pin(cold_input),
                'declared_cold_predecessor': _source_pin(selected),
                'current_source_history': journal_history['review'],
                'prior_cold_source_history': cold_history['review'],
                'prior_projection_is_physical_source': False,
                'physical_capture_rewritten': False,
                'whole_native': False,
            }
        def prior_capture(relative):
            return selected_take(root / relative)
        raw, predecessor_review = _review_scoped_caller(
            root, prior_capture, name, selected, expected)
        if predecessor_review is not None:
            predecessors[name] = (predecessor_review if cold_history is None else {
                'physical': _source_pin(physical), 'predecessor': _source_pin(raw),
                'historical_input': _source_pin(selected),
                'prior_scope_review': predecessor_review,
                'prior_projection_is_physical_source': False})
        else:
            raw = bootstrap_caller_predecessor(root, name, selected, expected, prior_capture)
            if raw != selected:
                predecessors[name] = {'physical': _source_pin(physical), 'predecessor': _source_pin(raw)}
        if deadline_projection is not None:
            if name not in predecessors:
                raise ValueError("bootstrap deadline caller lost its complete prior scope relation")
            predecessors[name] = {
                "physical": _source_pin(physical),
                "predecessor": _source_pin(raw),
                "historical_input": _source_pin(selected),
                "additive_deadline_caller_source_history": deadline_projection,
                "prior_scope_review": predecessors[name],
                "prior_projection_is_physical_source": False,
            }
        if proof_projection is not None:
            if name not in predecessors or _source_pin(raw) != expected:
                raise ValueError("bootstrap proof caller lost its complete original source relation")
            predecessors[name] = {
                "physical": _source_pin(physical),
                "predecessor": _source_pin(raw),
                "historical_input": _source_pin(selected),
                "additive_proof_caller_source_history": proof_projection,
                "prior_scope_review": predecessors[name],
                "prior_projection_is_physical_source": False,
            }
        if _source_pin(raw) == expected:
            continue
        if name == _JOURNAL_CALLER:
            if (scope_name != 'journal' or expected != _JOURNAL_ORIGINAL
                    or _source_pin(raw) != _JOURNAL_CURRENT):
                raise ValueError('bootstrap Journal original scope differs')
            helper = capture(_JOURNAL_HELPER)
            provenance = capture(_JOURNAL_FIXTURE)
            archive = capture(_JOURNAL_ARCHIVE)
            if (_source_pin(helper) != _JOURNAL_HELPER_PIN
                    or _source_pin(provenance) != _JOURNAL_FIXTURE_PIN
                    or _source_pin(archive) != _JOURNAL_ORIGINAL):
                raise ValueError('bootstrap Journal preparation authority changed')
            from tests import hia_journal_installed_preparation as preparation
            if Path(preparation.__file__).read_bytes() != helper:
                raise ValueError('bootstrap imported a different Journal preparation')
            if cold_history is not None:
                from tools import hia_cold_caller_sources as cold_sources
                detail = cold_sources.journal_preparation_from_predecessor(
                    root, cold_input, selected, expected, take=cold_take)
                if journal_history is not None:
                    detail = {**detail, 'current_journal_source_projection': journal_successors[name]}
            elif raw == physical:
                detail = preparation.admit_source(root, name, raw, expected)
            else:
                from tests.hia_installed_distribution_history import journal_preparation_source
                detail = journal_preparation_source(root, physical, expected, take=capture_path)

            actual = {item: _source_pin(captured[item]) for item in
                      (_JOURNAL_CALLER, _JOURNAL_HELPER, _JOURNAL_FIXTURE, _JOURNAL_ARCHIVE)}
            actual[name] = _source_pin(raw)
            if (canonical(detail['captured_files']) != canonical(actual)
                    or detail['original_method_ids'] != scope['ordered_ids']):
                raise ValueError('bootstrap Journal source admission differs from captured scope')
            journal_adjustments[name] = detail
            continue
        if name != _DIAGNOSTICS_CALLER:
            raise ValueError('an original complete caller module changed: ' + name)
        helper = capture(_DIAGNOSTICS_SOURCE)
        provenance = capture(_DIAGNOSTICS_FIXTURE)
        if (_source_pin(helper) != _DIAGNOSTICS_SOURCE_PIN
                or _source_pin(provenance) != _DIAGNOSTICS_FIXTURE_PIN):
            raise ValueError('bootstrap caller diagnostic authority changed')
        from tests import hia_caller_diagnostics_admission as diagnostics
        if Path(diagnostics.__file__).read_bytes() != helper:
            raise ValueError('bootstrap caller imported a different diagnostic admission')
        if expected != diagnostics.ORIGINAL:
            raise ValueError('bootstrap caller diagnostic original identity differs')
        adjustments[name] = diagnostics.admit(
            name, raw, expected['sha256'], provenance)
    for history in cold_histories:
        native_history.verify_unchanged(history)
        for name, review in history['review']['native_cold_caller_sources'].items():
            if name in cold_adjustments and cold_adjustments[name] != review:
                raise ValueError('bootstrap native cold source reviews disagree')
            cold_adjustments[name] = review
    for history in journal_cold_histories:
        native_history.verify_unchanged(history)
    for history in journal_histories:
        caller_view.verify_unchanged(history)
    for name, raw in captured.items():
        if (root / name).read_bytes() != raw:
            raise ValueError('bootstrap caller captured bytes changed: ' + name)
    proof = {
        'schema': 'hepta.hia.service-bootstrap-caller-source-admission.v1',
        'scope': scope_name,
        'authority': {'path': FIXTURE, **_source_pin(frozen)},
        'original_files': dict(scope['files']),
        'original_modules': list(scope['modules']),
        'original_ordered_ids': list(scope['ordered_ids']),
        'original_outer_seconds': scope['outer_seconds'],
        'reviewed_diagnostic_source_adjustments': adjustments,
        'captured_files': {name: _source_pin(raw) for name, raw in captured.items()},
        'terminal_reread_identical': True,
        'original_inventory_bytes_unchanged': True,
        'production_source_exceptions': [],
        'whole_native': False,
    }
    if journal_successors:
        proof['reviewed_current_journal_caller_adjustments'] = journal_successors
    if cold_adjustments:
        proof['reviewed_native_cold_caller_adjustments'] = cold_adjustments
    if predecessors:
        proof['reviewed_scope_predecessors'] = predecessors
    if journal_adjustments:
        proof['reviewed_journal_installed_preparation_source_adjustments'] = journal_adjustments
    return scope, proof


def bind_scope_admission_to_source_capture(proof, source_digests):
    """Close the interval between source admission and the whole-source seal."""
    for name, expected in proof['captured_files'].items():
        if source_digests.get(name) != expected['sha256']:
            raise ValueError('bootstrap caller admission differs from source capture: ' + name)


def current_caller_inventory(scope, proof):
    """Plan all physical methods after admitting their complete source relations."""
    from tools import hia_agent_deadline_source_history as deadline
    from tools import hia_agent_proof_source_history as checker
    original = list(scope['ordered_ids'])
    additions = []
    relations = proof.get('reviewed_scope_predecessors', {})
    for history, class_name, slot in (
            (deadline, 'AgentRunnerDeadlineTests', 'additive_deadline_caller_source_history'),
            (checker, 'ProofContractTests', 'additive_proof_caller_source_history')):
        physical_pin = proof['captured_files'].get(history.CALLER)
        fixture_current = (history is deadline and physical_pin == _DEADLINE_FIXTURE_CURRENT)
        if physical_pin != history.CURRENT and not fixture_current:
            continue
        relation = relations.get(history.CALLER, {}).get(slot)
        if (type(relation) is not dict
                or relation.get('physical_current') != history.CURRENT
                or relation.get('complete_predecessor') != history.PRIOR
                or relation.get('exact_additional_test_methods') != list(history.ADDED_METHODS)):
            raise ValueError('current caller methods lack their complete admitted source relation')
        fixture_relation = relation.get('fixture_successor')
        if fixture_current:
            if (type(fixture_relation) is not dict
                    or fixture_relation.get('physical_current') != _DEADLINE_FIXTURE_CURRENT
                    or fixture_relation.get('complete_predecessor') != _DEADLINE_CURRENT
                    or fixture_relation.get('reader') != {
                        'path': _DEADLINE_FIXTURE_HISTORY, **_DEADLINE_FIXTURE_HISTORY_PIN}
                    or proof['captured_files'].get(_DEADLINE_FIXTURE_HISTORY)
                        != _DEADLINE_FIXTURE_HISTORY_PIN
                    or fixture_relation.get('complete_inverse_and_forward_replay_verified') is not True
                    or fixture_relation.get('current_product_execution_qualified') is not False):
                raise ValueError('current deadline inventory lost its exact fixture source relation')
        elif fixture_relation is not None:
            raise ValueError('retained deadline input has an unrelated fixture source relation')
        module = history.CALLER[:-3].replace('/', '.')
        if module not in scope['modules']:
            raise ValueError('additional caller module is outside its original scope')
        additions.extend(module + '.' + class_name + '.' + name for name in history.ADDED_METHODS)
    if (len(set(original)) != len(original) or len(set(additions)) != len(additions)
            or set(original).intersection(additions)):
        raise ValueError('current caller inventory repeats an original or additional method')
    planned = []
    for module in scope['modules']:
        planned.extend(sorted(name for name in original + additions
                              if name.rsplit('.', 2)[0] == module))
    if ([name for name in planned if name not in additions] != original
            or len(planned) != len(original) + len(additions)):
        raise ValueError('current caller inventory lost or reordered an original method')
    return {
        'schema': 'hepta.hia.complete-current-caller-inventory.v1',
        'original_ordered_ids': original,
        'additional_ordered_ids': [name for name in planned if name in additions],
        'complete_ordered_ids': planned,
        'original_modules': list(scope['modules']),
        'original_outer_seconds': scope['outer_seconds'],
        'all_current_methods_unfiltered': True,
        'original_inventory_bytes_unchanged': True,
    }


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scope',choices=('ordinary','journal','context'),required=True)
    choice=parser.add_mutually_exclusive_group(required=True)
    choice.add_argument('--cold-report',type=Path)
    choice.add_argument('--development-manifest',type=Path)
    parser.add_argument('--development-compiler',type=Path)
    parser.add_argument('--journal-development-manifest',type=Path)
    parser.add_argument('--evidence',type=Path,required=True)
    args=parser.parse_args()
    if (args.cold_report is not None and args.development_compiler is not None
            or args.development_manifest is not None and args.development_compiler is None):
        raise ValueError('DEV caller scope requires its declared same-compiler image; cold is exclusive')
    raw=(ROOT/FIXTURE).read_bytes()
    if sha256(raw).hexdigest()!=FIXTURE_SHA256:raise ValueError('caller scope bytes differ')
    scope,source_admission=admit_original_scope(ROOT,args.scope)
    if scope!=json.loads(raw)['scopes'][args.scope]:
        raise ValueError('admitted Bootstrap scope differs from the original inventory')
    from tools.hia_selfhost_contract import file_digests
    from tools.run_hia_unittest_gate import load_declared_suite
    from tools.build_hia_service_bootstrap import build
    from hepta import hia_agent_service as api,hia_service_bootstrap_native as native
    # The explicit import below is kept separate from corpus discovery.
    before=file_digests()
    bind_scope_admission_to_source_capture(source_admission,before)
    args.evidence.mkdir(mode=0o700,parents=True,exist_ok=False)
    cold_inputs = None
    if args.cold_report is not None:
        from tools.hia_cold_compiler import read_cold_build_inputs
        cold_inputs = read_cold_build_inputs(args.cold_report)
        compiler = cold_inputs.compiler
        manifest=build(args.evidence/'bootstrap',compiler,args.cold_report)
        mode='MATCHING_SOURCE_COLD_COMPLETE_CALLERS'
    else:
        compiler=args.development_compiler.resolve(strict=True)
        manifest=args.development_manifest.resolve(strict=True)
        mode='DEVELOPMENT_COMPLETE_CALLERS'
    compiler_raw=compiler.read_bytes();manifest_raw=manifest.read_bytes();manifest_value=json.loads(manifest_raw)
    if sha256(compiler_raw).hexdigest()!=manifest_value['compiler_sha256']:
        raise ValueError('caller image was not produced by its declared compiler')
    image=native.installed_service_bootstrap(str(manifest))
    runtime_environment={native.SELECTOR:str(manifest)}
    if args.scope=='journal':
        prefix='HEPTA_HIA_AGENT_JOURNAL'
    elif args.scope=='context':
        prefix='HEPTA_HIA_SERVICE_CONTEXT'
    else:prefix=None
    if prefix is not None:
        runtime_environment[prefix+'_EVIDENCE']=str(args.evidence/'original-component')
        if args.cold_report is not None:
            runtime_environment[prefix+'_COLD_REPORT']=str(args.cold_report)
        else:
            if args.scope=='journal':
                if args.journal_development_manifest is None:
                    raise ValueError('the original journal DEV gate requires its actual development manifest')
                journal_raw=args.journal_development_manifest.read_bytes()
                journal_value=json.loads(journal_raw)
                if journal_value['compiler_sha256']!=sha256(compiler_raw).hexdigest():
                    raise ValueError('journal and bootstrap were built by different compilers')
                runtime_environment[prefix+'_DEVELOPMENT_MANIFEST']=str(args.journal_development_manifest.resolve(strict=True))
            else:
                runtime_environment[prefix+'_DEVELOPMENT_COMPILER']=str(compiler)
    inventory=current_caller_inventory(scope,source_admission)
    planned=inventory['complete_ordered_ids'];started=[];stopped=[];selected_originals=[];unselected_originals=[]
    frames=Counter();entries=Counter();active=['outside-test']
    frames_by_test={};entries_by_test={}
    closed_ids=list(CLOSED_ADMINISTRATOR_IDS.get(args.scope,()))
    if any(name not in planned for name in closed_ids):
        raise ValueError('closed administrator method is not in its pinned original suite')
    saved_selectors={};boundaries=[];boundary_errors=[];administrator_artifacts={}
    class Result(unittest.TextTestResult):
        def startTest(self,test):
            name=test.id();active[0]=name;started.append(name)
            if name in closed_ids:
                selected=os.environ.pop(native.SELECTOR,None)
                saved_selectors[name]=selected
                boundaries.append({'test':name,'event':'start','selector_before':selected,
                    'selector_after':os.environ.get(native.SELECTOR)})
                if selected!=str(manifest):
                    boundary_errors.append({'test':name,'reason':'outer selector differs before original closed scope'})
            super().startTest(test)
        def stopTest(self,test):
            name=test.id()
            if name in closed_ids:
                before_restore=os.environ.get(native.SELECTOR)
                selected=saved_selectors.pop(name,None)
                if selected is None:os.environ.pop(native.SELECTOR,None)
                else:os.environ[native.SELECTOR]=selected
                boundaries.append({'test':name,'event':'stop','selector_before':before_restore,
                    'selector_after':os.environ.get(native.SELECTOR)})
                if before_restore is not None or selected!=str(manifest):
                    boundary_errors.append({'test':name,'reason':'original closed scope did not restore its selector boundary'})
                records={}
                for basename in ('bundle.json','composition.json'):
                    path=args.evidence/'original-component'/'four-owner-composition'/basename
                    try:
                        payload=path.read_bytes()
                    except OSError as error:
                        boundary_errors.append({'test':name,'reason':'original administrator artifact unavailable',
                            'basename':basename,'error':type(error).__name__})
                    else:
                        records[basename]={'path':str(path.resolve()),'bytes':len(payload),
                            'sha256':sha256(payload).hexdigest()}
                administrator_artifacts[name]=records
            stopped.append(name);super().stopTest(test);active[0]='outside-test'
    initializer=native.ServiceBootstrapFrame.__init__;entry=image._entry
    originals=dict(api._SERVICE_BOOTSTRAP_REFERENCES)
    def counted_frame(frame,selected,*values,**kw):
        if selected is not image:raise AssertionError('caller selected an undeclared bootstrap image')
        initializer(frame,selected,*values,**kw);frames[str(frame.mode)]+=1
        frames_by_test.setdefault(active[0],Counter())[str(frame.mode)]+=1
    def counted_entry(source,size,output,capacity,state,extent):
        request=struct.unpack('<16Q',ctypes.string_at(source,size))
        code=entry(source,size,output,capacity,state,extent)
        if code!=native.OUTPUT_BYTES or request[0]!=native.REQUEST_MAGIC:
            raise AssertionError('caller returned a different actual ABI')
        entries[str(request[1])]+=1
        entries_by_test.setdefault(active[0],Counter())[str(request[1])]+=1
        return code
    def note_retained(mode):
        if os.environ.get(native.SELECTOR) is not None:
            selected_originals.append(active[0]);raise AssertionError('selected bootstrap used retained original')
        unselected_originals.append({'test':active[0],'mode':mode})
    def retained_init(self,state_root,*,artifact_roots=()):
        note_retained(1)
        call={'callee':originals[1],'self':self,'state_root':state_root,'artifact_roots':artifact_roots}
        del self,state_root,artifact_roots
        return call.pop('callee')(call.pop('self'),call.pop('state_root'),artifact_roots=call.pop('artifact_roots'))
    def retained_close(self):
        note_retained(2)
        call={'callee':originals[2],'self':self}
        del self
        return call.pop('callee')(call.pop('self'))
    def retained_profiles(self):
        note_retained(3)
        call={'callee':originals[3],'self':self}
        del self
        return call.pop('callee')(call.pop('self'))
    def retained_profile(self,ref,name):
        note_retained(4)
        call={'callee':originals[4],'self':self,'ref':ref,'name':name}
        del self,ref,name
        return call.pop('callee')(call.pop('self'),call.pop('ref'),call.pop('name'))
    def retained_program(self,ref):
        note_retained(5)
        call={'callee':originals[5],'self':self,'ref':ref}
        del self,ref
        return call.pop('callee')(call.pop('self'),call.pop('ref'))
    began=time.monotonic()
    with ExitStack() as stack:
        stack.enter_context(patch.dict(os.environ,runtime_environment))
        stack.enter_context(patch.object(native.ServiceBootstrapFrame,'__init__',counted_frame))
        stack.enter_context(patch.object(image,'_entry',counted_entry))
        stack.enter_context(patch.dict(api._SERVICE_BOOTSTRAP_REFERENCES,{1:retained_init,2:retained_close,3:retained_profiles,4:retained_profile,5:retained_program}))
        suite,actual=load_declared_suite(scope['modules'])
        if list(actual)!=planned:raise ValueError('runtime TestLoader differs from the complete admitted current caller inventory')
        result=unittest.TextTestRunner(verbosity=2,resultclass=Result).run(suite)
    if cold_inputs is not None:
        cold_inputs.unchanged()
    after=file_digests();stable=before==after
    stable=stable and compiler.read_bytes()==compiler_raw and manifest.read_bytes()==manifest_raw and (ROOT/FIXTURE).read_bytes()==raw
    success=(result.wasSuccessful() and not result.skipped and not result.expectedFailures and not result.unexpectedSuccesses
             and started==planned and stopped==planned and stable and not selected_originals
             and sum(frames.values())>0 and sum(entries.values())>0
             and not boundary_errors and not saved_selectors and set(administrator_artifacts)==set(closed_ids)
             and all(not frames_by_test.get(name) and not entries_by_test.get(name) for name in closed_ids))
    report={'schema':'hepta.hia.service-bootstrap-complete-callers.v2','status':'PASS' if success else 'HOLD',
        'qualification_mode':mode,'scope':args.scope,'modules':scope['modules'],'planned':planned,
        'started':started,'stopped':stopped,'tests_run':result.testsRun,
        'failures':[x.id() for x,_ in result.failures],'errors':[x.id() for x,_ in result.errors],
        'skipped':[(x.id(),reason) for x,reason in result.skipped],
        'selected_retained_calls':selected_originals,'explicitly_unselected_retained_calls':unselected_originals,
        'frames_by_mode':dict(frames),'actual_entries_by_event':dict(entries),
        'frames_by_test':{key:dict(value) for key,value in frames_by_test.items()},
        'entries_by_test':{key:dict(value) for key,value in entries_by_test.items()},
        'closed_administrator_method_ids':closed_ids,'closed_administrator_boundaries':boundaries,
        'selection_boundary_errors':boundary_errors,'closed_administrator_artifacts':administrator_artifacts,
        'old_administrator_bundle_enlarged':False,'all_original_methods_claimed_bootstrap_selected':False,
        'source_before':before,'source_after':after,'source_unchanged':stable,
        'caller_source_admission':source_admission,
        'current_caller_inventory':inventory,
        'manifest_path':str(manifest),'manifest_sha256':sha256(manifest_raw).hexdigest(),
        'actual_image_sha256':image.image_sha256,'compiler_sha256':sha256(compiler_raw).hexdigest(),
        'elapsed_seconds':time.monotonic()-began,'outer_budget_seconds':scope['outer_seconds'],
        'old_admin_bundles_or_clear_environment_scopes_modified':False,'whole_native':False}
    (args.evidence/'report.json').write_bytes(canonical(report)+b'\n')
    raise SystemExit(0 if success else 1)
if __name__=='__main__':
    main()
