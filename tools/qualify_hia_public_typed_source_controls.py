"""Run the complete retained CI controls in their explicitly recovered source tree.

The public/typed package reader validates every complete source relation first.
The entire predecessor package is then recovered through those frozen inverses.
The actual source capture keeps its original bytes and descriptor identities.
Each later control rechecks both trees against the immutable preparation receipt.
These historical controls grant no current native production or delivery status.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shlex
import stat
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from tools import hia_public_typed_produced_package_successor as package
from tools import hia_public_typed_source_profile as domain
from tools import hia_public_typed_source_history as source_history
from tools import hia_public_typed_workflow as workflow
from tools import qualify_hia_current_source_derivation as previous

SELF = 'tools/qualify_hia_public_typed_source_controls.py'
SCHEMA = 'hepta.hia.public-typed-retained-source-controls.v1'
EXECUTED_SOURCE = Path(__file__).read_bytes()
LAYERS = (
    'tools.hia_public_typed_produced_package_successor',
    'tools.hia_public_typed_native_package_successor',
    'tools.hia_worker_compat_native_package_successor',
    'tools.hia_worker_compat_capacity_package_successor',
    'tools.hia_common_native_package_successor',
    'tools.hia_common_operator_package_successor',
    'tools.hia_typed_native_package_successor',
    'tools.hia_typed_borrowed_package_successor',
)
STOP = 'tools.hia_integrated_package_successor'
LEGACY_AUTHORITY_COUNT = 1912
LEGACY_METADATA = (141018, '2941b8975de700181ae328bb9073e63e36827931f81eb0b6f543d47230a17edf')
COMMANDS = {
    'bridge-controls': ('tools/qualify_hia_background_bridge_generation_controls.py',),
    'generation-controls': ('tools/hia_generation_source_derivation.py', 'retained-controls'),
    'generation-qualification': ('tools/qualify_hia_generation_source_derivation.py',),
}
require, pin = workflow.require, workflow.pin


def canonical(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def normalized(value):
    return json.loads(canonical(value))


def declared_suites(raw):
    """Recover all four complete selector groups from the frozen workflow."""
    require(pin(raw) == workflow.BEFORE, 'complete original control workflow differs')
    found = []
    lines = raw.decode().splitlines()
    for index, line in enumerate(lines):
        prefix = 'python -B tools/run_hia_unittest_gate.py '
        if not line.lstrip().startswith(prefix):
            continue
        command = line.strip()
        at = index
        while command.endswith('\\'):
            at += 1
            require(at < len(lines), 'original unittest command is truncated')
            command = command[:-1] + lines[at].strip()
        argv = shlex.split(command.split('2>&1', 1)[0])
        require(argv[:3] == ['python', '-B', 'tools/run_hia_unittest_gate.py'],
                'original unittest executable differs')
        modules = tuple(argv[3:])
        require(modules and len(modules) == len(set(modules))
                and all(re.fullmatch(r'tests\.[A-Za-z_][A-Za-z_0-9]*', n) for n in modules),
                'complete original unittest selector group differs')
        found.append(modules)
    require(len(found) == 4 and len(set(found)) == 4,
            'all four distinct original unittest selector groups are required')
    return tuple(found)


def frame_program(raw):
    """Select the complete original inline program without editing its AST."""
    require(pin(raw) == workflow.BEFORE, 'complete original frame workflow differs')
    lines = raw.decode().splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if " - <<'PY_FRAME'" in line]
    require(len(starts) == 1, 'one complete original frame program required')
    at = starts[0] + 1
    require(lines[at].strip().startswith('2>&1 | tee '), 'original frame log owner differs')
    at += 1
    body = []
    while at < len(lines) and lines[at].strip() != 'PY_FRAME':
        require(lines[at].startswith('          '), 'original frame indentation differs')
        body.append(lines[at][10:])
        at += 1
    require(at < len(lines) and body, 'complete original frame program is missing')
    return ''.join(body).encode()


def finalization_suites(raw):
    require(pin(raw) == workflow.FINALIZATION_BEFORE,
            'complete original publication control workflow differs')
    marker = b'          python -I -B tools/run_hia_unittest_gate.py \\\n'
    require(raw.count(marker) == 1, 'one entire original publication suite is required')
    tail = raw.split(marker, 1)[1].split(b'      - name:', 1)[0]
    names = tuple(line.strip().rstrip(b'\\').strip().decode() for line in tail.splitlines())
    require(names == ('tests.test_hia_background_bridge_feedback',
                      'tests.test_hia_background_bridge_successor',
                      'tests.test_hia_background_bridge_publication'),
            'complete original publication test group differs')
    return names


def complete_retained_view(capture):
    """Validate the whole chain once, then use each validated full inverse."""
    require(capture.root == ROOT and capture.read(SELF) == EXECUTED_SOURCE,
            'actual source control owner differs from its executing bytes')
    require(capture.read(workflow.SELF) == Path(workflow.__file__).read_bytes(),
            'complete actual workflow selection source differs')
    require(pin(capture.read(workflow.ORIGINAL_PREREQUISITE_FIXTURE)) ==
            workflow.ORIGINAL_PREREQUISITE_FIXTURE_PIN,
            'complete original prerequisite source fixture differs')
    original_workflow = workflow.workflow_predecessor(capture.read(workflow.WORKFLOW))
    original_finalization = workflow.finalization_predecessor(capture.read(workflow.FINALIZATION))
    finalization_suites(original_finalization)
    require(domain.pin(capture.read(domain.AUTHORITY)) == domain.AUTHORITY_PIN,
            'actual public/typed source authority differs')
    # profile() recursively calls every frozen previous.profile(). Repeating
    # those validations at each level would duplicate the same full proof.
    selected = package.profile(capture.read)
    layer, read, proofs = package, capture.read, []
    for module_name in LAYERS:
        require(layer.__name__ == module_name, 'complete package predecessor order differs')
        profile_raw = read(layer.PROFILE)
        require(layer.pin(profile_raw) == layer.PROFILE_PIN
                and layer.canonical(selected) == profile_raw,
                'validated complete predecessor profile differs: ' + module_name)
        proofs.append({'reader': layer.SELF, 'reader_pin': pin(read(layer.SELF)),
                       'profile': layer.PROFILE, 'profile_pin': pin(profile_raw)})
        read = layer.retained_reader(read, selected)
        layer = layer.previous
        if layer.__name__ != STOP:
            profile_raw = read(layer.PROFILE)
            require(layer.pin(profile_raw) == layer.PROFILE_PIN,
                    'complete nested predecessor profile differs')
            selected = json.loads(profile_raw)
            require(layer.canonical(selected) == profile_raw,
                    'nested predecessor profile is not canonical')
    require(layer.__name__ == STOP, 'complete retained package boundary differs')
    require(len(json.loads(read(domain.AUTHORITY))['paths']) == LEGACY_AUTHORITY_COUNT,
            'historical source controls did not recover their entire authority')
    require(pin(read(domain.METADATA)) == LEGACY_METADATA,
            'historical source controls did not recover their entire metadata')
    # The development Worker record is checkout-only. The complete package
    # inverse restores its native table and policy, but stops at the CP record.
    # Recover all three full endpoints through the original source-history
    # readers so the retained record describes those exact old native bytes.
    history = source_history.load_relation()
    for name in (source_history.SELF, source_history.PROFILE,
                 source_history.previous.SELF, source_history.previous.RELATION):
        capture.read(name)
    original_profile = previous.load_profile(capture.root)
    capture.read(previous.PROFILE)
    worker_originals = {}
    for role, name in previous.WORKER_PATHS.items():
        require(name == source_history.WORKER_PATHS[role],
                'complete original Worker role path differs')
        raw = capture.read(name)
        cp = source_history.worker_predecessor(role, raw, relation=history)
        old = source_history.previous.worker_predecessor(role, cp)
        require(dict(zip(('bytes', 'sha256'), pin(old))) ==
                original_profile['worker_records'][role]['after'],
                'complete Worker history did not restore its original control endpoint')
        worker_originals[name] = old
        if role != 'record':
            require(read(name) == old,
                    'package and complete source Worker inverses disagree')
    old_record = json.loads(worker_originals[previous.WORKER_PATHS['record']])
    require(old_record['table_bytes'] == len(worker_originals[previous.WORKER_PATHS['table']])
            and old_record['table_sha256'] == sha256(worker_originals[previous.WORKER_PATHS['table']]).hexdigest()
            and old_record['source_sha256'] == sha256(worker_originals[previous.WORKER_PATHS['policy']]).hexdigest(),
            'entire historical Worker record does not bind its native table and policy')
    underlying = read

    def retained(name):
        raw = underlying(name)
        if name == workflow.WORKFLOW:
            require(raw == capture.read(name), 'package history changed a checkout-only workflow')
            return original_workflow
        if name == workflow.FINALIZATION:
            require(raw == capture.read(name), 'package history changed a checkout-only publication workflow')
            return original_finalization
        if name in worker_originals:
            return worker_originals[name]
        return raw

    return retained, proofs, original_workflow


class HistoricalInputs:
    """A named read-only historical view, never a replacement PhysicalInputs."""
    def __init__(self, root, read, verify):
        self.root, self.read, self.verify = root, read, verify


def checkout_modes(source):
    raw = subprocess.check_output(
        ['/usr/bin/git', '--no-replace-objects', '-C', str(source), 'ls-files', '--stage', '-z'],
        env=dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0'), timeout=30)
    result = {}
    for entry in raw.split(b'\0'):
        if not entry:
            continue
        header, encoded = entry.split(b'\t', 1)
        mode, oid, stage = header.decode('ascii').split()
        name = encoded.decode('utf-8')
        require(stage == '0' and mode in ('100644', '100755')
                and name not in result and re.fullmatch('[0-9a-f]{40}', oid),
                'complete checkout index has an unresolved or nonregular source')
        result[name] = 0o644 if mode == '100644' else 0o755
    require(result, 'complete checkout index is empty')
    return result, pin(raw)


def source_names(capture, retained, original_workflow, modes):
    historical = HistoricalInputs(capture.root, retained, capture.verify)
    names = set(previous.fixture_names(historical))
    from tools import hia_generation_source_derivation as generation
    require(retained(generation.SELF) == Path(generation.__file__).read_bytes(),
            'complete original strict-NDU fixture owner differs')
    # Execute the original complete fourteen-input dependency selector. Its
    # original oracle, construction evidence and whole-source refusals remain
    # active; these checkout-only documents are not installed package members.
    dependencies = generation.retained_fixture_inputs(historical)
    require(len(dependencies) == 14, 'complete original strict-NDU support is required')
    names.update(dependencies)
    names.update(package.CHECKOUT_ONLY)
    names.add(workflow.FINALIZATION)
    names.update(('tools/run_hia_unittest_gate.py', 'tools/qualify_hia_cold_driver_frame.py'))
    names.update(command[0] for command in COMMANDS.values())
    names.update(module.replace('.', '/') + '.py'
                 for group in declared_suites(original_workflow) for module in group)
    # Retain the whole tracked checkout observer domain: Python readers,
    # assembly inputs and complete historical fixtures. A source-only fixture
    # must not accidentally omit an input excluded from installed packages.
    names.update(name for name in modes if name.startswith(('tools/', 'tests/')))
    names.difference_update((SELF, workflow.SELF))
    names.discard(workflow.ORIGINAL_PREREQUISITE_FIXTURE)
    names.discard('tests/test_hia_public_typed_source_workflow.py')
    require(SELF not in names and workflow.SELF not in names,
            'new checkout observers leaked into their historical fixture')
    require(names <= set(modes), 'a historical source is absent from the complete Git index')
    return sorted(names)


def prepare(source, destination):
    source, destination = Path(source).absolute(), Path(destination).absolute()
    require(source == ROOT and source == source.resolve(strict=True),
            'complete actual checkout root required')
    require(destination.parent == destination.parent.resolve(strict=True)
            and not destination.exists() and not destination.is_symlink()
            and source not in destination.parents and destination not in source.parents,
            'a fresh external historical control directory is required')
    capture = previous.PhysicalInputs(source)
    retained, proofs, old_workflow = complete_retained_view(capture)
    modes, index_pin = checkout_modes(source)
    names = source_names(capture, retained, old_workflow, modes)
    destination.mkdir(mode=0o700)
    fixture = destination / 'historical-source'
    fixture.mkdir(mode=0o700)
    rows = {}
    for name in names:
        physical, historical = capture.read(name), retained(name)
        target = fixture / name
        target.parent.mkdir(parents=True, exist_ok=True)
        physical_mode = stat.S_IMODE((source / name).stat().st_mode)
        # Git's original regular-file mode is independent of the current
        # checkout's umask. Restore it only inside this historical fixture.
        mode = modes[name]
        with target.open('xb') as stream:
            stream.write(historical)
        target.chmod(mode)
        rows[name] = {'physical': pin(physical), 'historical': pin(historical),
                      'physical_mode': physical_mode, 'mode': mode}
    history_capture = previous.PhysicalInputs(fixture)
    for name in names:
        require(pin(history_capture.read(name)) == tuple(rows[name]['historical']),
                'complete historical file readback differs: ' + name)
    capture.verify()
    history_capture.verify()
    require(checkout_modes(source) == (modes, index_pin),
            'complete Git source mode inventory changed during preparation')
    receipt = {
        'schema': SCHEMA, 'scope': 'complete-git-checkout-retained-controls',
        'source': str(source), 'source_root_identity': capture._identity,
        'historical_source': str(fixture), 'historical_root_identity': history_capture._identity,
        'actual_source_profile': domain.PROFILE, 'actual_source_count': domain.SOURCE_COUNT,
        'git_index_pin': index_pin,
        'historical_source_count': LEGACY_AUTHORITY_COUNT,
        'original_workflow': workflow.BEFORE, 'package_relations': proofs,
        'original_suites': declared_suites(old_workflow),
        'original_finalization_suites': finalization_suites(retained(workflow.FINALIZATION)),
        'original_frame_program': pin(frame_program(old_workflow)),
        'physical_captures': capture.rows, 'historical_captures': history_capture.rows,
        'complete_source_relations': rows,
        'physical_capture_rewritten': False, 'native_production_claimed': False,
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
    }
    raw = canonical(receipt)
    with (destination / 'capture.json').open('xb') as stream:
        stream.write(raw)
    require((destination / 'capture.json').read_bytes() == raw,
            'complete historical preparation receipt readback differs')
    return sha256(raw).hexdigest()


def validate(source, destination, expected):
    require(type(expected) is str and re.fullmatch('[0-9a-f]{64}', expected) is not None,
            'the independently passed complete preparation digest is required')
    source, destination = Path(source).absolute(), Path(destination).absolute()
    require(source == ROOT and destination == destination.resolve(strict=True),
            'actual source or retained control directory is redirected')
    receipt_capture = previous.PhysicalInputs(destination)
    raw = receipt_capture.read('capture.json')
    require(sha256(raw).hexdigest() == expected, 'complete retained preparation receipt differs')
    receipt = json.loads(raw)
    require(canonical(receipt) == raw and receipt['schema'] == SCHEMA
            and receipt['source'] == str(source)
            and receipt['historical_source'] == str(destination / 'historical-source')
            and receipt['actual_source_profile'] == domain.PROFILE
            and receipt['actual_source_count'] == domain.SOURCE_COUNT
            and receipt['historical_source_count'] == LEGACY_AUTHORITY_COUNT
            and all(receipt[n] is False for n in ('physical_capture_rewritten',
                'native_production_claimed', 'whole_cold_qualified', 'whole_native_delivery_qualified')),
            'complete retained preparation scope differs')
    physical = previous.PhysicalInputs(source)
    historical = previous.PhysicalInputs(destination / 'historical-source')
    require(list(physical._identity) == receipt['source_root_identity']
            and list(historical._identity) == receipt['historical_root_identity'],
            'source root descriptor identity differs')
    for capture, key in ((physical, 'physical_captures'), (historical, 'historical_captures')):
        require(receipt[key], 'empty source capture is forbidden')
        for name in receipt[key]:
            capture.read(name)
        require(normalized(capture.rows) == receipt[key],
                'complete source bytes or descriptor identity changed: ' + key)
    require(physical.read(SELF) == EXECUTED_SOURCE,
            'actual source control owner changed after preparation')
    modes, index_pin = checkout_modes(source)
    require(list(index_pin) == receipt['git_index_pin'],
            'complete Git source mode inventory changed after preparation')
    original = historical.read(workflow.WORKFLOW)
    require(normalized(declared_suites(original)) == receipt['original_suites']
            and list(pin(frame_program(original))) == receipt['original_frame_program'],
            'complete original control plan differs')
    require(list(finalization_suites(historical.read(workflow.FINALIZATION))) ==
            receipt['original_finalization_suites'],
            'complete original publication control plan differs')
    for name, row in receipt['complete_source_relations'].items():
        require(list(pin(physical.read(name))) == row['physical']
                and list(pin(historical.read(name))) == row['historical']
                and stat.S_IMODE((physical.root / name).stat().st_mode) == row['physical_mode']
                and modes[name] == row['mode']
                and stat.S_IMODE((historical.root / name).stat().st_mode) == row['mode'],
                'complete historical file relation differs: ' + name)
    receipt_capture.verify()
    return receipt, physical, historical, receipt_capture


def run(args):
    receipt, physical, historical, receipt_capture = validate(args.source, args.fixture, args.pin)
    original = historical.read(workflow.WORKFLOW)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', GITHUB_WORKSPACE=str(historical.root))
    stdin = None
    if args.command == 'gate':
        modules = tuple(args.modules[1:] if args.modules[:1] == ['--'] else args.modules)
        groups = declared_suites(original)
        require(modules in groups, 'one entire original unittest selector group is required')
        label = 'gate-' + str(groups.index(modules) + 1)
        command = [sys.executable, '-B', 'tools/run_hia_unittest_gate.py', *modules]
    elif args.command == 'finalization-gate':
        label = args.command
        modules = finalization_suites(historical.read(workflow.FINALIZATION))
        command = [sys.executable, '-I', '-B', 'tools/run_hia_unittest_gate.py', *modules]
    elif args.command in COMMANDS:
        label = args.command
        command = [sys.executable, '-I', '-B', *COMMANDS[args.command],
                   '--source', str(historical.root), '--output', str(Path(args.output).absolute())]
    else:
        require(args.command == 'frame-current', 'registered complete source control required')
        output = Path(args.output).absolute()
        require(env.get('HIA_DERIVATION') == str(output), 'original frame output root differs')
        cache = output / 'digest-memo-empty-cache'
        require(cache.is_dir() and not tuple(cache.iterdir()), 'original frame cache must be empty')
        label = 'frame-current'
        command = [sys.executable, '-I', '-B', '-X', 'pycache_prefix=' + str(cache), '-']
        stdin = frame_program(original)
    # Every original owner retains its own unchanged deadline. The enclosing
    # workflow retains its original limit; this observer does not extend it.
    child = subprocess.run(command, cwd=historical.root, env=env, input=stdin)
    physical.verify()
    historical.verify()
    receipt_capture.verify()
    report = {
        'schema': SCHEMA, 'control': label, 'preparation_sha256': args.pin,
        'command': command, 'returncode': child.returncode,
        'actual_source_profile': domain.PROFILE, 'actual_source_count': domain.SOURCE_COUNT,
        'historical_source_count': LEGACY_AUTHORITY_COUNT,
        'original_suites': receipt['original_suites'] if args.command == 'gate' else None,
        'physical_capture_rewritten': False, 'whole_cold_qualified': False,
        'whole_native_delivery_qualified': False,
        'historical_native_frame_executed': args.command == 'frame-current',
    }
    report_path = Path(args.fixture) / (label + '.json')
    with report_path.open('xb') as stream:
        stream.write(canonical(report))
    require(child.returncode == 0, 'complete original retained source control failed: ' + label)
    print(json.dumps({'control': label, 'report': str(report_path), 'passed': True}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    prepare_parser = commands.add_parser('prepare')
    prepare_parser.add_argument('--source', type=Path, required=True)
    prepare_parser.add_argument('--output', type=Path, required=True)
    prepare_parser.add_argument('--github-output', type=Path)
    for name in ('gate', 'finalization-gate', *COMMANDS, 'frame-current'):
        selected = commands.add_parser(name)
        selected.add_argument('--source', type=Path, required=True)
        selected.add_argument('--fixture', type=Path, required=True)
        selected.add_argument('--pin', required=True)
        if name == 'gate':
            selected.add_argument('modules', nargs=argparse.REMAINDER)
        elif name != 'finalization-gate':
            selected.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'prepare':
        digest = prepare(args.source, args.output)
        if args.github_output is not None:
            with args.github_output.open('a', encoding='ascii') as stream:
                stream.write('sha256=' + digest + '\n')
        print(digest)
    else:
        run(args)


if __name__ == '__main__':
    main()
