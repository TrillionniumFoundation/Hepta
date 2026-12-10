"""Select source-only generation derivation observers with exact predecessors.

The current native authority and every installed/sdist support member stay
unchanged. Historical controls run only in a complete named data fixture. Their
results do not qualify the current generation catalog or native execution.
"""
from __future__ import annotations

import argparse
import ast
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_source_derivation as current
from tools import qualify_hia_current_source_derivation as previous
from tools import hia_generation_native_prepare as preparation
from tools import hia_generation_composite_successor as composite

SELF = 'tools/hia_generation_source_derivation.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
QUALIFIER = 'tools/qualify_hia_generation_source_derivation.py'
TEST = 'tests/test_hia_generation_source_derivation.py'
PROFILE = 'tests/fixtures/hia_generation_source_derivation_v1.json'
SUPPORT = (PROFILE, TEST, SELF, QUALIFIER)
WORKFLOW = previous.WORKFLOW
PROFILE_PIN = {'bytes': 9668, 'sha256': '71262f25731980b1687f976bcbd2df6d883d8c28e9cf8f4d5fc05b212a835144'}
PRIOR_WORKFLOW = {'bytes': 34968, 'sha256': 'e786c09bf74a0bd5134e67c03292309e0d50639050b38f525dc036843af46c92'}
CURRENT_CAPTURE_PIN = (8179, '0b949cfe8ad3194e1ac69cb443e407c7eab3559cacfc21f977ac8bcb07b16827')
OLD_QUALIFIER_PIN = (22677, '61c7361caa8b64afc513cfa4a0480e7dee856b5692064c978f08bd1d1e391985')
CONTROL_MODULES = ('tests.test_hia_current_source_derivation',
                   'tests.test_hia_generation_identity_catalog_author')
CONTROL_CLASSES = ('CurrentSourceDerivationTests', 'GenerationIdentityCatalogAuthorTests')
CONTROL_COUNTS = (18, 11)
ORIGINAL_PINS = {
    'tools/hia_current_source_derivation.py': CURRENT_CAPTURE_PIN,
    'tools/qualify_hia_current_source_derivation.py': OLD_QUALIFIER_PIN,
    'tests/test_hia_current_source_derivation.py': (23891, 'e309fc75a0824db1f44ba0d1f4a23de0dc7d25ed6cd95bfbd0c2a416d9da1c25'),
    'tests/test_hia_generation_identity_catalog_author.py': (10171, 'a3b0609e3db46c12c5e31f20afaaa9b0205b9691444a27fdcaeaddacf9130031'),
    'tools/run_hia_unittest_gate.py': (2935, '3adb7e277e8b5b6dbfb4b7225c84b6c1b73fa98ff7fe32f34bf01a46c74b7fa4'),
    previous.PROFILE: (14924, '87d2d376ace6be0f43781364e364356025bade91a2b34ddbe55e9c068b743677'),
}
CURRENT_PRODUCTS = {
    'docs/HIA_GENERATION_IDENTITY_COMPONENT_CATALOG.json': (3370, '7b1a5fe8b107151f5f620cfa12745786260a90fb417e4fcf766ce077297dcee8'),
    'examples/hia_bootstrap/generation_component_identity_catalog.hepta': (57099, '53a5214c2699e815334c5eaaba567880966b532cbaba8b82525d34a72efacb48'),
    'examples/hia_bootstrap/release_stage_generation_root.hiastd': (107716, 'ccbcea70afdfef5e8df57ac82dbeca5683264431b62361ced75a9a39b450722d'),
    'examples/hia_bootstrap/release_stage_generation_sidecar.hiastd': (71117, '2754e95c4e2b6c9e1b0fdf7b565df67a62a907bc027c4e31dc3b63e4668fc40f'),
}
CORE_CONTROLS = 'tests/test_hia_generation_composite_successor.py'
GENERATION_PACKAGE_SUPPORT = (
    'tests/fixtures/hia_generation_native_contract_production_v1.json',
    'tests/fixtures/hia_generation_package_source_successor_v1.json',
    'tests/test_hia_generation_package_successor.py',
    'tools/generate_hia_generation_package_successor.py',
    'tools/hia_generation_package_successor.py',
    *preparation.SOURCES, CORE_CONTROLS,
    'docs/hia_generation_borrowed_composite_evidence/README.md',
)
WATCHES = tuple(dict.fromkeys((*SUPPORT, *GENERATION_PACKAGE_SUPPORT,
                              *CURRENT_PRODUCTS)))
require, pin, canonical = previous.require, previous.pin, previous.canonical


def choose_workflow(before):
    """Apply an enumerated selection while preserving every other workflow byte."""
    require(type(before) is bytes and pin(before) == PRIOR_WORKFLOW,
            'complete current derivation workflow predecessor differs')
    raw = before
    marker = b"      - 'tests/fixtures/hia_current_source_derivation_v1.json'\n"
    added = b''.join(("      - '" + name + "'\n").encode() for name in WATCHES
                     if ("      - '" + name + "'\n").encode() not in before)
    edits = (
        (marker, marker + added, 1),
        (b'tests.test_hia_current_source_derivation \\\n',
         b'tests.test_hia_generation_source_derivation tests.test_hia_generation_composite_successor \\\n', 1),
        (b'tests.test_hia_generation_identity_catalog_author tests.test_hia_scalar_reference_sealing ',
         b'tests.test_hia_scalar_reference_sealing ', 1),
        (b'          python -I -B tools/qualify_hia_current_source_derivation.py \\\n',
         b'          python -I -B tools/hia_generation_source_derivation.py retained-controls \\\n'
         b'            --source "$GITHUB_WORKSPACE" --output "$HIA_DERIVATION/generation-predecessor-controls" \\\n'
         b'            2>&1 | tee "$HIA_DERIVATION/generation-predecessor-controls.log"\n'
         b'          python -I -B tools/qualify_hia_generation_source_derivation.py \\\n', 1),
        (b'python -I -B tools/hia_current_native_prepare.py ',
         b'python -I -B tools/hia_generation_native_prepare.py ', 1),
        (b'            --native-source-profile current-package-rank-status-1912-v1 \\\n',
         b'            --native-source-profile current-package-rank-status-1912-v1 \\\n'
         b'            --generation-composite-profile generation-borrowed-composites-v1 \\\n', 1),
        (b'from tools.hia_current_source_derivation import validate_preparation_selection',
         b'from tools.hia_generation_source_derivation import validate_preparation_selection', 2),
        (b'tools/hia_current_source_derivation.py capture-products ',
         b'tools/hia_generation_source_derivation.py capture-products ', 1),
    )
    for old, new, count in edits:
        require(raw.count(old) == count, 'generation workflow selection anchor differs')
        raw = raw.replace(old, new)
    restored = raw
    for old, new, count in reversed(edits):
        require(restored.count(new) == count, 'generation workflow inverse anchor differs')
        restored = restored.replace(new, old)
    require(restored == before, 'complete generation workflow inverse differs')
    return raw


def load_profile(root=ROOT, *, read=None):
    root = Path(root)
    read = (lambda name: (root / name).read_bytes()) if read is None else read
    require(read(SELF) == EXECUTED_SOURCE, 'generation derivation imported another physical observer')
    raw = read(PROFILE)
    require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN,
            'complete generation derivation profile differs')
    value = json.loads(raw)
    require(type(value) is dict and set(value) == {
        'schema', 'scope', 'base_commit', 'workflow', 'original_sources',
        'selection_sources', 'new_source_pins', 'support', 'control_modules',
        'control_counts', 'sdist_support_added', 'native_authority_changed',
        'native_execution_claimed', 'whole_native_delivery_qualified'}
        and canonical(value) == raw and value['schema'] == 'hepta.hia.generation-source-derivation.v1'
        and value['scope'] == 'complete-git-checkout-ci-observers'
        and value['base_commit'] == 'd096a9e723fdcad4484b8f518e22a5591258d050'
        and value['support'] == list(SUPPORT)
        and value['control_modules'] == list(CONTROL_MODULES)
        and value['control_counts'] == list(CONTROL_COUNTS)
        and all(value[name] is False for name in ('sdist_support_added',
            'native_authority_changed', 'native_execution_claimed', 'whole_native_delivery_qualified')),
        'generation derivation changed its source-only scope')
    originals = {name: dict(zip(('bytes', 'sha256'), row)) for name, row in ORIGINAL_PINS.items()}
    require(value['original_sources'] == originals, 'generation retained source pin domain differs')
    for name, expected in originals.items():
        require(pin(read(name)) == expected, 'complete original derivation source differs: ' + name)
    require(set(value['selection_sources']) == set(preparation.SOURCES) | {CORE_CONTROLS},
            'generation derivation selection source domain differs')
    for name, expected in value['selection_sources'].items():
        require(pin(read(name)) == expected, 'generation selection source differs: ' + name)
    require(set(value['new_source_pins']) == {QUALIFIER, TEST},
            'generation new source observer domain differs')
    for name, expected in value['new_source_pins'].items():
        require(pin(read(name)) == expected, 'generation source observer differs: ' + name)
    relation = value['workflow']
    require(relation['path'] == WORKFLOW and relation['before'] == PRIOR_WORKFLOW,
            'generation workflow predecessor endpoint differs')
    physical = read(WORKFLOW)
    before = previous.predecessor(physical, relation)
    require(choose_workflow(before) == physical,
            'generation workflow changed another original step or gate')
    for name, expected in CURRENT_PRODUCTS.items():
        require(current.pin(read(name)) == expected, 'actual generation product source differs: ' + name)
    composite.load_profile(root, read=read)
    names = set(previous.splices._names(read('MANIFEST.in')))
    names.update(previous.source_inventory(read('tools/hia_selfhost_contract.py')))
    names.update(json.loads(read(current.current.AUTHORITY))['paths'])
    require(not set(SUPPORT).intersection(names),
            'source-only generation observer entered an installed or native source domain')
    return value


def workflow_predecessor(raw, *, profile=None):
    profile = load_profile() if profile is None else profile
    old = previous.predecessor(raw, profile['workflow'])
    require(choose_workflow(old) == raw, 'complete generation workflow forward replay differs')
    return old


def validate_preparation_selection(report, source):
    """Retain every current selector check and additionally authenticate generation."""
    original = current.current.service.retained_function(
        current, 'validate_preparation_selection', CURRENT_CAPTURE_PIN)
    require(original(report, source) is True, 'original current preparation selection failed')
    require('generation_composite_successor' in report,
            'generation preparation selection record is missing')
    preparation.unchanged(Path(source), report['generation_composite_successor'])
    return True


def product_scope(namespace=None):
    selected = current.current.service.retained_function(
        current, 'product_scope', CURRENT_CAPTURE_PIN,
        {'validate_preparation_selection': validate_preparation_selection})
    return selected(namespace)


def capture_products(source, preparation_path, source_input, expected_head, output):
    return product_scope()['capture'](source, preparation_path, source_input, expected_head, output)


def original_control_ids(read):
    identities = []
    for module, class_name, count in zip(CONTROL_MODULES, CONTROL_CLASSES, CONTROL_COUNTS, strict=True):
        path = module.replace('.', '/') + '.py'
        raw = read(path)
        require(current.pin(raw) == ORIGINAL_PINS[path], 'complete predecessor test module differs')
        classes = [n for n in ast.parse(raw).body if isinstance(n, ast.ClassDef) and n.name == class_name]
        require(len(classes) == 1, 'predecessor test class inventory differs')
        methods = sorted(n.name for n in classes[0].body
                         if isinstance(n, ast.FunctionDef) and n.name.startswith('test_'))
        require(len(methods) == len(set(methods)) == count, 'predecessor method inventory differs')
        identities.extend(module + '.' + class_name + '.' + name for name in methods)
    require(len(identities) == len(set(identities)) == 29, 'complete 18+11 predecessor domain differs')
    return identities


def retained_fixture_inputs(capture):
    """Capture the complete declared strict-NDU dependency domain for old c2."""
    from tools import hia_ndu_binding_successor as strict
    _, selected = strict.predecessors(capture.read)
    names = {strict.SELF, strict.PROFILE, strict.RANK, strict.GRAPH,
             selected['construction']['path'], *selected['unchanged_historical_oracles'],
             *selected['source_relations'], *selected['host_source_relations']}
    require(len(names) == 14, 'complete strict-NDU fixture dependency domain differs')
    result = {name: capture.read(name) for name in sorted(names)}
    capture.verify()
    return result


def write_retained_fixture(capture, replacements, destination):
    """Keep the old writer intact and add only its omitted declared evidence."""
    physical = retained_fixture_inputs(capture)
    require(not set(physical).intersection(replacements),
            'strict-NDU evidence cannot replace historical data inputs')
    records = previous.write_fixture(capture, replacements, destination)
    for name, raw in physical.items():
        mode = (capture.root / name).stat().st_mode & 0o7777
        expected = (pin(raw), mode)
        target = destination / name
        if name in records:
            require(records[name] == expected and target.read_bytes() == raw,
                    'declared strict-NDU fixture input differs: ' + name)
        else:
            require(not target.exists(), 'undeclared fixture target already exists: ' + name)
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as stream:
                stream.write(raw)
            target.chmod(mode)
            records[name] = expected
        require(target.read_bytes() == raw and target.stat().st_mode & 0o7777 == mode
                and capture.read(name) == raw,
                'strict-NDU fixture input changed during publication: ' + name)
    capture.verify()
    return records, {name: {'physical': pin(raw), 'mode': records[name][1]}
                     for name, raw in physical.items()}


def verify_retained_fixture(capture, records, fixture):
    """Apply the complete terminal readback to every original and added member."""
    for name, (expected_pin, mode) in records.items():
        path = fixture / name
        require(pin(path.read_bytes()) == expected_pin and path.stat().st_mode & 0o7777 == mode,
                'complete predecessor fixture changed at terminal readback: ' + name)
    capture.verify()


CONTROL_CHILD = r'''
from pathlib import Path
import json,sys,unittest
root,output,modules,expected=Path(sys.argv[1]),Path(sys.argv[2]),json.loads(sys.argv[3]),json.loads(sys.argv[4])
sys.path.insert(0,str(root))
from tools.run_hia_unittest_gate import load_declared_suite
suite,ids=load_declared_suite(modules)
if list(ids)!=expected or suite.countTestCases()!=29:
    raise ValueError('complete original 18+11 IDs differ')
class Observed(unittest.TextTestResult):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.started=[];self.ended=[]
    def startTest(self,test):
        self.started.append(test.id());super().startTest(test)
    def stopTest(self,test):
        self.ended.append(test.id());super().stopTest(test)
result=unittest.TextTestRunner(verbosity=2,resultclass=Observed).run(suite)
clean=all(not getattr(result,k) for k in ('failures','errors','skipped','expectedFailures','unexpectedSuccesses'))
record={'expected_ids':expected,'started':result.started,'ended':result.ended,'tests_run':result.testsRun,
        'failures':len(result.failures),'errors':len(result.errors),'skips':len(result.skipped),
        'expected_failures':len(result.expectedFailures),'unexpected_successes':len(result.unexpectedSuccesses)}
record['passed']=result.wasSuccessful() and clean and result.testsRun==29 and result.started==expected==result.ended
output.write_text(json.dumps(record,indent=2)+'\n')
raise SystemExit(0 if record['passed'] else 1)
'''


def retained_controls(source, output):
    source, output = Path(source).resolve(strict=True), Path(output).absolute()
    require(source == ROOT and not output.exists() and not output.is_relative_to(source),
            'generation predecessor controls require their source and a new external output')
    output.mkdir(mode=0o700, parents=True)
    capture = previous.PhysicalInputs(source)
    profile = load_profile(source, read=capture.read)
    expected = original_control_ids(capture.read)
    replacements = composite.predecessors(capture.read)
    require(set(replacements) == set(CURRENT_PRODUCTS), 'four complete predecessor inputs required')
    replacements[WORKFLOW] = workflow_predecessor(capture.read(WORKFLOW), profile=profile)
    with tempfile.TemporaryDirectory(prefix='hia-generation-retained-', dir=output) as temporary:
        directory = Path(temporary)
        fixture = directory / 'source'
        records, fixture_dependencies = write_retained_fixture(capture, replacements, fixture)
        tmp = directory / 'temporary'
        tmp.mkdir(mode=0o700)
        result = subprocess.run([sys.executable, '-I', '-B', '-c', CONTROL_CHILD,
            str(fixture), str(output / 'original-results.json'), json.dumps(CONTROL_MODULES), json.dumps(expected)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=240,
            env={**os.environ, 'TMPDIR': str(tmp), 'PYTHONDONTWRITEBYTECODE': '1'})
        (output / 'original.stdout').write_bytes(result.stdout)
        (output / 'original.stderr').write_bytes(result.stderr)
        require((output / 'original-results.json').is_file(), 'complete predecessor controls did not finish')
        observed = json.loads((output / 'original-results.json').read_bytes())
        verify_retained_fixture(capture, records, fixture)
        require(load_profile(source, read=capture.read) == profile,
                'generation selection changed during predecessor controls')
    record = {'schema': 'hepta.hia.generation-derivation-predecessor-controls.v1',
              'passed': result.returncode == 0 and observed['passed'] is True,
              'historical': observed, 'fixture_files': len(records),
              'retained_fixture_dependencies': fixture_dependencies,
              'data_predecessors': {name: {'physical': dict(zip(('bytes', 'sha256'), capture.rows[name][:2])),
                                          'historical': pin(raw)} for name, raw in replacements.items()},
              'current_generation_catalog_qualified': False, 'physical_capture_rewritten': False,
              'native_execution_claimed': False, 'whole_native_delivery_qualified': False}
    (output / 'report.json').write_bytes(canonical(record))
    require(record['passed'], 'original 18+11 predecessor controls failed; see original.stderr')
    print(json.dumps({'passed': True, 'original_derivation_controls': 18,
                      'original_catalog_controls': 11, 'current_generation_catalog_qualified': False}))
    return record


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'retained-controls':
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('command', choices=('retained-controls',))
        parser.add_argument('--source', type=Path, required=True)
        parser.add_argument('--output', type=Path, required=True)
        args = parser.parse_args()
        return retained_controls(args.source, args.output)
    selected = current.current.service.retained_function(
        current, 'main', CURRENT_CAPTURE_PIN, {'capture_products': capture_products})
    return selected()


if __name__ == '__main__':
    from tools.hia_background_bridge_generation_derivation import generation_main
    generation_main()
