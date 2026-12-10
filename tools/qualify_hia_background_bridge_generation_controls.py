"""Run all 12+27 original generation cases in a complete named data fixture.

The actual checkout, both complete frozen test modules, every fixture member,
and the selected workflow are captured separately. This is historical control
evidence; it does not qualify current native construction or installation.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_background_bridge_generation_derivation as current

SELF = 'tools/qualify_hia_background_bridge_generation_controls.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
ORIGINALS = (
    ('tests.test_hia_generation_source_derivation', 'GenerationSourceDerivationTests',
     12, 15073, 'db59cbc13b9b8812ce81929f423adaa619e8ff3121668b93c218c09ca35d525f'),
    ('tests.test_hia_generation_composite_successor', 'GenerationCompositeSuccessor',
     27, 15357, '7595d658dcd4147b53fe7eed169e0c0c65dd1ad8f09767c348263b05bd72d3ab'),
)
require, pin = current.require, current.pin


def original_ids(read):
    result = []
    for module, class_name, count, size, digest in ORIGINALS:
        raw = read(module.replace('.', '/') + '.py')
        require(type(raw) is bytes and (len(raw), sha256(raw).hexdigest()) == (size, digest),
                'complete original generation control source differs: ' + module)
        classes = [node for node in ast.parse(raw).body
                   if isinstance(node, ast.ClassDef) and node.name == class_name]
        require(len(classes) == 1, 'original generation class inventory differs')
        names = sorted(node.name for node in classes[0].body
                       if isinstance(node, ast.FunctionDef) and node.name.startswith('test_'))
        require(len(names) == len(set(names)) == count,
                'original generation method inventory differs')
        result.extend(module + '.' + class_name + '.' + name for name in names)
    require(len(result) == len(set(result)) == 39, 'complete original 12+27 identities differ')
    return result


def selected_inputs(capture):
    require(capture.read(SELF) == EXECUTED_SOURCE,
            'generation control observer imported another physical source')
    profile, bridge, _, previous = current.capture_selection(capture)
    replacements = dict(previous)
    replacements.update({name: current.source_predecessor(name, capture.read(name))
                         for name in current.ORIGINAL_SOURCES})
    replacements[current.WORKFLOW] = current.workflow_predecessor(capture.read(current.WORKFLOW))
    require(len(replacements) == 12, 'complete generation fixture predecessor domain differs')
    dependencies = current.generation.retained_fixture_inputs(capture)
    base = set(current.qualifier.previous.fixture_names(capture))
    extra = {*current.generation.SUPPORT, *current.FIXTURE_AUTHORS, *dependencies}
    names = base | extra
    require(set(replacements) <= names, 'a complete generation predecessor is outside the fixture')
    for name in sorted(extra):
        capture.read(name)
    ids = original_ids(capture.read)
    capture.verify()
    return replacements, sorted(names), ids, profile, bridge


def write_fixture(capture, replacements, names, destination):
    def fixture_names(owner):
        require(owner is capture, 'generation fixture physical owner changed')
        return list(names)

    original = current.generation.current.current.service.retained_function(
        current.qualifier.previous, 'write_fixture', current.generation.OLD_QUALIFIER_PIN,
        {'fixture_names': fixture_names})
    return original(capture, replacements, destination)


CHILD = r'''
from hashlib import sha256
from pathlib import Path
import json,sys,unittest
root,output,expected,originals=Path(sys.argv[1]),Path(sys.argv[2]),json.loads(sys.argv[3]),json.loads(sys.argv[4])
sys.path.insert(0,str(root))
modules=[row[0] for row in originals]
for module,_,_,size,digest in originals:
    raw=(root/(module.replace('.','/')+'.py')).read_bytes()
    if (len(raw),sha256(raw).hexdigest())!=(size,digest):
        raise ValueError('complete original generation control source differs: '+module)
from tools.run_hia_unittest_gate import load_declared_suite
suite,ids=load_declared_suite(modules)
if list(ids)!=expected or suite.countTestCases()!=39:
    raise ValueError('complete original 12+27 identities differ')
for module in modules:
    if Path(sys.modules[module].__file__).resolve()!=root/(module.replace('.','/')+'.py'):
        raise ValueError('original generation controls imported another physical module')
class Observed(unittest.TextTestResult):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.started=[];self.ended=[]
    def startTest(self,test):
        self.started.append(test.id());super().startTest(test)
    def stopTest(self,test):
        self.ended.append(test.id());super().stopTest(test)
result=unittest.TextTestRunner(verbosity=2,resultclass=Observed).run(suite)
record={'expected_ids':expected,'started':result.started,'ended':result.ended,'tests_run':result.testsRun,
        'failures':len(result.failures),'errors':len(result.errors),'skips':len(result.skipped),
        'expected_failures':len(result.expectedFailures),'unexpected_successes':len(result.unexpectedSuccesses)}
clean=all(not getattr(result,k) for k in ('failures','errors','skipped','expectedFailures','unexpectedSuccesses'))
record['passed']=result.wasSuccessful() and clean and result.testsRun==39 and result.started==expected==result.ended
output.write_text(json.dumps(record,indent=2)+'\n')
raise SystemExit(0 if record['passed'] else 1)
'''


def run(source, output):
    source, output = Path(source).resolve(strict=True), Path(output).absolute()
    require(source == ROOT and not output.exists() and not output.is_relative_to(source),
            'original generation controls require their source and a new external output')
    output.mkdir(mode=0o700, parents=True)
    capture = current.qualifier.previous.PhysicalInputs(source)
    replacements, names, ids, profile, bridge = selected_inputs(capture)
    with tempfile.TemporaryDirectory(prefix='hia-bridge-generation-controls-', dir=output) as directory:
        fixture = Path(directory) / 'source'
        records = write_fixture(capture, replacements, names, fixture)
        temporary = Path(directory) / 'temporary'
        temporary.mkdir(mode=0o700)
        started = time.monotonic_ns()
        try:
            process = subprocess.run([sys.executable, '-I', '-B', '-c', CHILD,
                str(fixture), str(output / 'original-results.json'), json.dumps(ids), json.dumps(ORIGINALS)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=240,
                env={**os.environ, 'TMPDIR': str(temporary), 'PYTHONDONTWRITEBYTECODE': '1'})
            (output / 'original.stdout').write_bytes(process.stdout)
            (output / 'original.stderr').write_bytes(process.stderr)
            (output / 'original-process.json').write_bytes(current.generation.canonical({
                'returncode': process.returncode, 'timeout_seconds': 240,
                'elapsed_ns': time.monotonic_ns() - started,
                'stdout': pin(process.stdout), 'stderr': pin(process.stderr),
                'completed_report': (output / 'original-results.json').is_file()}))
        except subprocess.TimeoutExpired as error:
            (output / 'original.stdout').write_bytes(error.stdout or b'')
            (output / 'original.stderr').write_bytes(error.stderr or b'')
            (output / 'original-process.json').write_bytes(current.generation.canonical({
                'passed': False, 'status': 'deadline_exceeded', 'timeout_seconds': 240,
                'elapsed_ns': time.monotonic_ns() - started}))
            raise
        finally:
            current.generation.verify_retained_fixture(capture, records, fixture)
        require((output / 'original-results.json').is_file(),
                'complete original generation controls did not produce their final report')
        observed = json.loads((output / 'original-results.json').read_bytes())
        repeated = selected_inputs(capture)
        require(repeated[:3] == (replacements, names, ids)
                and repeated[3:] == (profile, bridge),
                'current generation sources changed after historical execution')
    capture.verify()
    report = {
        'schema': 'hepta.hia.background-bridge-generation-predecessor-controls.v1',
        'passed': process.returncode == 0 and observed['passed'] is True,
        'historical': observed, 'fixture_files': len(records),
        'data_predecessors': {name: {
            'physical': dict(zip(('bytes', 'sha256'), capture.rows[name][:2])),
            'historical': pin(raw)} for name, raw in replacements.items()},
        'original_source_pins': {module.replace('.', '/') + '.py':
            {'bytes': size, 'sha256': digest} for module, _, _, size, digest in ORIGINALS},
        'physical_capture': capture.rows,
        'physical_capture_rewritten': False, 'native_execution_claimed': False,
        'current_generation_catalog_qualified': False, 'whole_native_delivery_qualified': False,
    }
    (output / 'report.json').write_bytes(current.generation.canonical(report))
    require(report['passed'], 'complete original 12+27 generation controls failed; see original.stderr')
    print(json.dumps({'passed': True, 'original_generation_source_controls': 12,
                      'original_generation_composite_controls': 27, 'tests_run': 39}))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    return run(args.source, args.output)


if __name__ == '__main__':
    main()
