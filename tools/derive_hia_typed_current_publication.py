"""Derive typed source products with the complete original native observers.

Phase A starts from an exact clean, explicit 1924-source checkout. It runs the
original seven-root preseed, the complete typed/current bridge preparation, and
the original Git/descriptor product observer. Only native producer stdout can
become the new contract. Actual changed source products remain pending review
and a separate commit; this phase cannot publish or qualify thirteen products.

Phase B requires the exact manifest and contract pins observed in phase A and
a new clean reviewed commit. It runs the complete original nine-stage chain,
requiring byte-identical preparation, all thirteen products, two independent
frontend constructions and the complete portable inverse. Cold and installed
qualification remain separate fresh gates.

Run with Python -I -B. The optional root transport must contain the unchanged
10d5d035788cf61cad9db5cb83063d4d0e777fa7 carrier and its parent. No remote
operation, contract field synthesis, legacy 1912 expectation update or package
custody mutation is performed here. Private owner/request evidence is retained.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import os
from pathlib import Path
import re
import stat
import struct
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import derive_hia_background_bridge_publication as retained
from tools import export_hia_borrowed_u64_bootstrap as export
from tools import hia_typed_current_source_derivation as selected
from tools import hia_typed_current_source_profile as typed
from tools import hia_native_prepare_process as prepare_process
from tools import hia_selfhost_process_owner as process_owner

SELF = 'tools/derive_hia_typed_current_publication.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
RETAINED_PIN = {'bytes': 27855, 'sha256': 'fc646350d61a2685f653e896e69835a736cb0957920839fa1fac72b05e8f94ed'}
SCHEMA = 'hepta.hia.typed-current-publication-observation.v1'
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
PREPARE_STAGES = ('source-input', 'preseed', 'preparation', 'preparation-products')
DERIVE_STAGES = (*PREPARE_STAGES, 'authoring', 'construction', 'bootstrap-export',
                 'frontend', 'portable-projection')
need, pin, encoded, original = retained.need, retained.pin, retained.encoded, retained.original


def checked_retained_source():
    raw = Path(retained.__file__).read_bytes()
    need(raw == retained.EXECUTED_SOURCE and pin(raw) == RETAINED_PIN,
         'complete original nine-stage publication observer differs')
    return raw


def retained_initializer():
    """Retain the entire original constructor in a separate explicit namespace."""
    tree = ast.parse(checked_retained_source())
    classes = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'Observation']
    need(len(classes) == 1, 'complete original observation class differs')
    nodes = [node for node in classes[0].body if isinstance(node, ast.FunctionDef) and node.name == '__init__']
    need(len(nodes) == 1, 'complete original observation constructor differs')
    selected_tree = typed.current.service.replace_constants(ast.Module(body=nodes, type_ignores=[]), (
        (1912, 1924, 1), ('hepta.hia.background-bridge-publication-observation.v1', SCHEMA, 1)))
    scope = dict(vars(retained), SELF=SELF, EXECUTED_SOURCE=EXECUTED_SOURCE,
                 selected=selected, NATIVE_MANIFEST_PIN=None, NATIVE_CONTRACT_PIN=None)
    exec(compile(ast.fix_missing_locations(selected_tree), '<typed-current-publication-constructor>', 'exec'), scope)
    return scope['__init__']


def checked_product_pin(value, label):
    need(type(value) is dict and set(value) == {'bytes', 'sha256'}
         and type(value['bytes']) is int and 1 <= value['bytes'] <= 67108864
         and type(value['sha256']) is str and re.fullmatch('[0-9a-f]{64}', value['sha256']),
         'explicit complete native ' + label + ' pin required')
    return dict(value)


def retained_preparation_reader(manifest_pin, contract_pin):
    """Retain every original clean-source assertion with new explicit pins."""
    tree = ast.parse(checked_retained_source())
    classes = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'Observation']
    need(len(classes) == 1, 'complete original observation class differs')
    nodes = [node for node in classes[0].body if isinstance(node, ast.FunctionDef)
             and node.name == 'check_preparation']
    need(len(nodes) == 1, 'complete original preparation check inventory differs')
    chosen = typed.current.service.replace_constants(ast.Module(body=nodes, type_ignores=[]), (
        ('complete prepared 1912-source manifest differs', 'complete prepared 1924-source manifest differs', 1),))
    scope = dict(vars(retained), selected=selected,
                 NATIVE_MANIFEST_PIN=checked_product_pin(manifest_pin, 'manifest'),
                 NATIVE_CONTRACT_PIN=checked_product_pin(contract_pin, 'contract'))
    exec(compile(ast.fix_missing_locations(chosen), '<typed-committed-preparation-reader>', 'exec'), scope)
    return scope['check_preparation']


def derivation_program():
    """Select only the typed entries in the complete original nine-stage main."""
    nodes = [node for node in ast.parse(checked_retained_source()).body
             if isinstance(node, ast.FunctionDef) and node.name == 'main']
    need(len(nodes) == 1, 'complete original publication entry inventory differs')
    chosen = typed.current.service.replace_constants(ast.Module(body=nodes, type_ignores=[]), (
        ('tools/hia_current_source_derivation.py', selected.SELF, 1),
        ('tools/hia_background_bridge_native_prepare.py', selected.preparation.SELF, 1),
        ('tools/author_hia_native_distribution_frontend.py', 'tools/author_hia_typed_native_distribution_frontend.py', 1),
        ('CURRENT_BRIDGE_THIRTEEN_PRODUCTS_PASS', 'TYPED_CURRENT_THIRTEEN_PRODUCTS_PASS', 1),))
    chosen = selected.previous._statement_successor(chosen,
        "run('preparation', 'tools/hia_typed_current_native_prepare.py', "
        "[*common, '--base', args.expected_head, '--preseed', output / 'preseed', "
        "'--output', output / 'preparation', '--frontend-vm-profile', BORROWED_PROFILE, "
        "'--native-source-profile', AUTHORITY_PROFILE, '--generation-composite-profile', GENERATION_PROFILE, "
        "'--background-bridge-profile', selected.PROFILE])",
        "run('preparation', 'tools/hia_typed_current_native_prepare.py', "
        "[*common, '--base', args.expected_head, '--preseed', output / 'preseed', "
        "'--output', output / 'preparation', '--frontend-vm-profile', BORROWED_PROFILE, "
        "'--native-source-profile', AUTHORITY_PROFILE, '--generation-composite-profile', GENERATION_PROFILE, "
        "'--background-bridge-profile', selected.preparation.bridge.PROFILE])")
    return selected.previous._statement_successor(chosen,
        "run('preparation-products', selected.SELF, ['capture-products', '--background-bridge-profile', "
        "selected.PROFILE, *common, '--expected-head', args.expected_head, '--preparation', "
        "output / 'preparation', '--source-input', output / 'source-input', '--output', "
        "output / 'preparation-products'])",
        "run('preparation-products', selected.SELF, ['capture-products', '--authority-profile', "
        "selected.PROFILE, *common, '--expected-head', args.expected_head, '--preparation', "
        "output / 'preparation', '--source-input', output / 'source-input', '--output', "
        "output / 'preparation-products'])")


def derivation_function(manifest_pin, contract_pin):
    manifest_pin = checked_product_pin(manifest_pin, 'manifest')
    contract_pin = checked_product_pin(contract_pin, 'contract')
    def observation(source, expected_head, output, root_git_source):
        return CommittedObservation(source, expected_head, output, root_git_source,
            manifest_pin=manifest_pin, contract_pin=contract_pin)
    scope = dict(vars(retained), SELF=SELF, EXECUTED_SOURCE=EXECUTED_SOURCE, selected=selected,
                 AUTHORITY_PROFILE=typed.PROFILE, NATIVE_MANIFEST_PIN=manifest_pin,
                 NATIVE_CONTRACT_PIN=contract_pin, Observation=observation)
    exec(compile(ast.fix_missing_locations(derivation_program()), '<typed-current-nine-stage-publication>', 'exec'), scope)
    return scope['main']


def check_producer_input(raw, metadata, before, after):
    """Compare complete observed stdin with its actual pre-contract source bytes."""
    need(type(raw) is bytes and len(raw) >= 32, 'native producer input is incomplete')
    magic, metadata_bytes, inventory_bytes, reserved = struct.unpack_from('<8s3Q', raw)
    need(magic == b'HIASCG01' and reserved == 0
         and metadata_bytes == len(metadata) and len(raw) == 32 + metadata_bytes + inventory_bytes
         and raw[32:32 + metadata_bytes] == metadata, 'native producer metadata/frame differs')
    inventory = raw[32 + metadata_bytes:]
    need(len(inventory) >= 16 and inventory[:8] == b'HIASPI01'
         and struct.unpack_from('<Q', inventory, 8)[0] == 1924,
         'native producer source inventory header differs')
    cursor, records, previous = 16, {}, b''
    for _ in range(1924):
        need(cursor + 40 <= len(inventory), 'native producer source record is truncated')
        extent = struct.unpack_from('<Q', inventory, cursor)[0]
        digest = inventory[cursor + 8:cursor + 40]
        cursor += 40
        need(1 <= extent <= 4095 and cursor + extent <= len(inventory),
             'native producer source-name extent differs')
        name = inventory[cursor:cursor + extent]
        cursor += extent
        need(name > previous and original.relative(name.decode('ascii')),
             'native producer source order or path differs')
        records[name.decode('ascii')] = digest.hex()
        previous = name
    paths = set(after) - original.DEVELOPMENT_PLANS
    need(cursor == len(inventory) and set(records) == paths and len(paths) == 1924
         and CONTRACT in paths and set(before) == set(after),
         'complete native producer source domain differs')
    for name, digest in records.items():
        # The contract is deliberately excluded from its own source identity.
        # The producer still receives its real previous on-disk input digest.
        expected = before[name] if name == CONTRACT else after[name]
        need(expected is not None and digest == expected['sha256'],
             'native producer source bytes differ: ' + name)
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(), 'source_count': len(records),
            'metadata_bytes': metadata_bytes, 'inventory_bytes': inventory_bytes,
            'contract_input_is_actual_preparation_predecessor': True}


def capture_owner_call(directory, row, capture, read_source, *, parent_pid, source_root):
    """Read actual source-bound owner/request records, retaining original deadlines."""
    adapter, owner = prepare_process, process_owner
    need(read_source('tools/hia_native_prepare_process.py') == Path(adapter.__file__).read_bytes(),
         'preparation adapter differs from its exact admitted Git source')
    label = row['label']
    need(type(label) is str and re.fullmatch('[A-Za-z0-9_-]+', label), 'preparation call label differs')
    ownership = row['process_ownership']
    request_raw = capture.read(directory / (label + '.owner.json.request.json'), maximum=owner.MAX_REQUEST_BYTES)
    receipt_raw = capture.read(directory / (label + '.owner.json'), maximum=4 << 20)
    request, receipt = original.unique(request_raw), original.unique(receipt_raw)
    implementation = read_source('tools/hia_selfhost_process_owner.py')
    need(request_raw == owner.wire(request) and request['schema'] == owner.SCHEMA
         and request['implementation_sha256'] == sha256(implementation).hexdigest()
         and request['cleanup_seconds'] == 3
         and request['qualification_seconds'] == (30 if label == 'native-contract-producer' else 120)
         and request['deadline_ns'] - request['started_ns'] == request['qualification_seconds'] * 1_000_000_000
         and request['parent_pid'] == parent_pid and request['cwd'] == str(source_root),
         'preparation owner request source/deadline/parent differs')
    need(receipt.get('schema') == owner.SCHEMA
         and receipt.get('request_sha256') == sha256(request_raw).hexdigest()
         and receipt.get('implementation_sha256') == request['implementation_sha256']
         and receipt.get('parent_pid') == parent_pid
         and receipt.get('status') == 'OWNED_PROCESS_COMPLETED'
         and receipt.get('returncode') == row['returncode'] == 0
         and receipt.get('subreaper_enabled') is True
         and receipt.get('exit_observed_before_deadline') is True
         and receipt.get('timed_out') is False and receipt.get('event_overflow') is False
         and receipt.get('interrupted_signals') == []
         and receipt.get('cleanup', {}).get('complete') is True
         and receipt['cleanup'].get('observed_echild') is True
         and receipt['cleanup'].get('leader_reaped') is True
         and receipt['cleanup'].get('remaining_direct_children') == []
         and receipt['cleanup'].get('errors') == []
         and type(receipt['cleanup'].get('elapsed_ns')) is int
         and 0 <= receipt['cleanup']['elapsed_ns'] <= 3_000_000_000
         and all(event.get('kind') != 'owned_child_sigkill' for event in receipt.get('events', ())),
         'preparation owner did not prove complete original child ownership')
    need(all(ownership.get(key) == value for key, value in receipt.items())
         and ownership.get('receipt_sha256') == sha256(receipt_raw).hexdigest()
         and ownership.get('preparation_completed') is True
         and ownership.get('supervisor_returncode') == 0,
         'preparation call differs from the actual owner receipt')
    for field, suffix in (('stdout_path', '.stdout'), ('stderr_path', '.stderr'), ('receipt_path', '.owner.json')):
        need(request[field] == str(directory / (label + suffix)), 'preparation owner path escaped its stage')
    stdout = capture.read(directory / (label + '.stdout'), row['stdout'])
    stderr = capture.read(directory / (label + '.stderr'), row['stderr'])
    if 'input' in row:
        stdin = capture.read(directory / (label + '.input'), row['input'])
        if label == 'native-contract-producer':
            need(request['env'] == {'PATH': ''}, 'native contract producer environment differs')
        need(request['command'] == adapter._stdin_command(row['argv'],
            directory / (label + '.input'), stdin, request['env']),
            'native producer sealing command differs from the exact captured input')
    else:
        need(request['command'] == row['argv'], 'preparation owner selected another command')
    for suffix in ('.owner.json.stdout.log', '.owner.json.stderr.log'):
        capture.hash(directory / (label + suffix))
    return {'label': label, 'request': pin(request_raw), 'owner': pin(receipt_raw),
            'stdout': pin(stdout), 'stderr': pin(stderr), 'complete': True}


class PreparedInputs:
    """Explicit derived-output view; never rewrite original Git or capture rows."""
    def __init__(self, committed, after, capture):
        self.committed, self.after, self.capture = committed, after, capture
        self.root, self.head = committed.root, committed.head
        self.prepared_inputs = {}

    def read(self, name, expected=None):
        if name not in self.after:
            return self.committed.read(name, expected)
        declared = self.after[name]
        need(declared is not None and (expected is None or original.content_pin(expected) == declared),
             'prepared output is outside its complete actual after-source inventory: ' + name)
        raw = self.capture.read(self.root / name, declared)
        self.prepared_inputs[name] = dict(declared)
        return raw


class Observation(retained.Observation):
    __init__ = retained_initializer()

    def check_source_input(self):
        captured = self.document('source-input/report.json')
        need(captured['source_before'] == captured['source_after'] == self.identity
             and len(captured['files']) == 1924
             and captured['all_git_blob_and_descriptor_bytes_verified'] is True
             and captured['authority_profile'] == {'name': typed.PROFILE, 'paths': 1924,
                 'complete_authority': dict(zip(('bytes', 'sha256'), typed.AUTHORITY_PIN))}
             and captured['whole_cold_qualified'] is False
             and captured['production_authority_granted'] is False,
             'typed source input is not the exact complete Git/descriptor capture')
        raw = self.capture.read(self.output / 'source-input/source-manifest.hiasxm', captured['manifest'])
        rows = original.manifest(raw)
        authority = self.inputs.read(typed.AUTHORITY)
        typed.inverse_authority(authority)
        need(set(rows) == set(original.unique(authority)['paths']) and len(rows) == 1924
             and [row['path'] for row in captured['files']] == sorted(rows)
             and {row['path']: original.content_pin(row) for row in captured['files']} == rows
             and rows[typed.AUTHORITY] == pin(authority), 'typed source-input authority/domain differs')
        self.report['native_manifest_before'] = pin(raw)
        self.report['native_contract_before'] = rows[CONTRACT]
        self.save()
        return captured, raw, rows

    def retain_contract_predecessor(self, rows):
        """Keep old bytes through their Git object, outside new output custody."""
        mode, kind, blob = self.inputs.tree[CONTRACT]
        raw = original.git(self.source, 'cat-file', 'blob', blob)
        need(mode == '100644' and kind == 'blob'
             and retained.object_hash('blob', raw) == blob and pin(raw) == rows[CONTRACT],
             'complete committed native contract predecessor differs')
        path = self.output / 'source-before-native-contract.json'
        original.create(path, raw, 0o400)
        self.capture.read(path, rows[CONTRACT])
        self.report['native_contract_predecessor_capture'] = {
            'path': str(path), 'source_path': CONTRACT, 'git_blob': blob,
            'source_head': self.identity['head'], **pin(raw)}
        self.save()

    def check_preseed(self):
        seeds = self.document('preseed/report.json')
        need(seeds['passed'] is True and len(seeds['sources']) == 16 and len(seeds['invocations']) == 61,
             'complete original preseed invocation domain differs')
        roots, products, derivation, count = original.check_preseed(
            self.inputs, self.output / 'preseed', seeds, self.capture)
        need(len(roots) == 7 and count == 61, 'original seven roots or complete native invocations differ')
        self.report['preseed_complete_original_reader_passed'] = True
        self.save()
        return products

    def check_native_preparation(self, products, *, pending):
        prep = self.document('preparation/report.json')
        need(selected.validate_preparation_selection(prep, self.source)
             and prep['source'] == str(self.source) and prep['base_commit'] == self.identity['head'],
             'typed/bridge preparation did not retain its exact source selection')
        after = original.unique(self.capture.read(self.output / 'preparation/after-source-pins.json'))
        before = original.unique(self.capture.read(self.output / 'preparation/before-source-pins.json'))
        _, _, initial = self.check_source_input()
        need(set(after) == set(before) == set(initial) | original.DEVELOPMENT_PLANS
             and all(before[name] == row for name, row in initial.items()),
             'pending preparation changed the complete actual input/source domain')
        view = PreparedInputs(self.inputs, after, self.capture) if pending else self.inputs
        # This is the complete original exporter reader, with its existing
        # explicit borrowed-u64 metadata relation. Only the named source view
        # distinguishes actual pending outputs from committed input bytes.
        check = export.export_function().__globals__['check_preparation']
        sources, manifest, checked_after, base = check(view, self.output / 'preparation',
            prep, products, self.capture)
        need(after == checked_after and len(sources) == 1924 and base == self.identity['head'],
             'complete original preparation reader returned another source domain')
        prepared = next(row for row in self.report['commands'] if row['label'] == 'preparation')
        need(prepared['terminal'] is True and prepared['returncode'] == 0,
             'original preparation process group is not terminal')
        calls = [capture_owner_call(self.output / 'preparation', row, self.capture,
                    self.inputs.read, parent_pid=prepared['pid'], source_root=self.source) for row in prep['calls']]
        producer, = [row for row in prep['calls'] if row['label'] == 'native-contract-producer']
        need(producer['argv'] == [prep['native_producer']['path']]
             and pin(products['hia-source-contract']) == original.content_pin(prep['native_producer']),
             'native contract producer is not the fresh original-root product')
        stdin = self.capture.read(self.output / 'preparation/contract-producer-input.hiascg', producer['input'])
        need(stdin == self.capture.read(self.output / 'preparation/native-contract-producer.input', producer['input']),
             'native producer published input differs from its actual sealed stdin')
        packet = check_producer_input(stdin, view.read('docs/HIA_NATIVE_SELFHOST_METADATA.json'), before, after)
        contract = view.read(CONTRACT, prep['native_contract'])
        need(self.capture.read(self.output / 'preparation/native-contract-producer.stdout',
                               producer['stdout']) == contract,
             'pending contract is not the actual native producer stdout')
        self.report['pending_preparation' if pending else 'committed_preparation'] = {
            'scope': ('actual native output pending a reviewed commit' if pending else
                      'fresh native output equal to the exact committed source'),
            'passed': True, 'source_count': len(sources), 'source_manifest': pin(manifest),
            'native_contract': pin(contract), 'native_producer_input': packet, 'owner_calls': calls,
            'complete_original_preparation_reader_passed': True,
            'prepared_source_inputs': view.prepared_inputs if pending else {},
            'changed_sources': prep['changed_sources'],
            'changed_development_artifacts': prep['changed_development_artifacts'],
            'host_contract_fields_synthesized': False, 'physical_capture_rows_rewritten': False,
            'source_requires_reviewed_commit': pending, 'whole_cold_qualified': False,
            'whole_native_delivery_qualified': False}
        self.save()
        return prep

    def check_pending_preparation(self, products):
        return self.check_native_preparation(products, pending=True)


class CommittedObservation(Observation):
    def __init__(self, source, expected_head, output, root_git_source, *, manifest_pin, contract_pin):
        self.manifest_pin = checked_product_pin(manifest_pin, 'manifest')
        self.contract_pin = checked_product_pin(contract_pin, 'contract')
        self.committed_reader = retained_preparation_reader(self.manifest_pin, self.contract_pin)
        super().__init__(source, expected_head, output, root_git_source)
        self.report.update(phase='B-committed-native-products', source_requires_reviewed_commit=False,
            native_manifest=self.manifest_pin, native_contract=self.contract_pin,
            explicit_caller_product_pins=True, complete_original_nine_stage_entry=True)
        self.save()

    def check_preparation(self):
        _, raw, rows = self.check_source_input()
        need(pin(raw) == self.manifest_pin and rows[CONTRACT] == self.contract_pin,
             'committed source differs from the explicit new native product pins')
        self.committed_reader(self)
        prep = self.check_native_preparation(self.check_preseed(), pending=False)
        need(prep['changed_sources'] == [] and prep['changed_development_artifacts'] == []
             and original.git_identity(self.source) == self.identity,
             'committed native preparation changed its exact initial Git inputs')
        self.report['complete_original_committed_preparation_reader_passed'] = True
        self.save()

    def bind_delivery(self):
        need([row['label'] for row in self.report['commands']] == list(DERIVE_STAGES[:-1]),
             'complete original product stage order differs before publication')
        super().bind_delivery()


def retain_tree(capture, root):
    """Stream all actual stage evidence after its native owners are terminal."""
    result = {}
    for path in sorted(root.rglob('*')):
        info = path.lstat()
        if stat.S_ISDIR(info.st_mode):
            continue
        need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
             'stage evidence contains a nonregular or multiply-linked member')
        result[path.relative_to(root).as_posix()] = {**capture.hash(path), 'mode': stat.S_IMODE(info.st_mode)}
    return result


def prepare(source, expected_head, output, root_git_source):
    observation, started = None, time.monotonic_ns()
    output.mkdir(mode=0o700)
    try:
        observation = Observation(source, expected_head, output, root_git_source)
        observation.report.update(phase='A-preparation-pending-commit',
            native_products_published=False, thirteen_products_derived=False,
            source_requires_reviewed_commit=True, evidence_scope='private development observations')
        observation.save()
        original.create(output / 'hardware-before.json', encoded(retained.hardware()), 0o400)
        receipt = retained.restore_original_roots(root_git_source, output / 'original-roots')
        observation.report['original_root_receipt'] = {'path': str(receipt), **pin(receipt.read_bytes())}
        observation.save()
        common = ['--source', source]
        run = observation.run
        run('source-input', selected.SELF, ['capture-inputs', *common, '--expected-head', expected_head,
            '--expected-tree', observation.identity['tree'], '--output', output / 'source-input',
            '--authority-profile', typed.PROFILE])
        _, _, source_rows = observation.check_source_input()
        observation.retain_contract_predecessor(source_rows)
        run('preseed', 'tools/hia_native_cold_preseed.py',
            [*common, '--output', output / 'preseed', '--root-receipt', receipt])
        products = observation.check_preseed()
        run('preparation', selected.preparation.SELF,
            [*common, '--base', expected_head, '--preseed', output / 'preseed',
             '--output', output / 'preparation', '--frontend-vm-profile', retained.BORROWED_PROFILE,
             '--native-source-profile', typed.PROFILE, '--generation-composite-profile', retained.GENERATION_PROFILE,
             '--background-bridge-profile', selected.preparation.bridge.PROFILE])
        observation.check_pending_preparation(products)
        run('preparation-products', selected.SELF,
            ['capture-products', *common, '--expected-head', expected_head,
             '--source-input', output / 'source-input', '--preparation', output / 'preparation',
             '--output', output / 'preparation-products', '--authority-profile', typed.PROFILE])
        products = observation.document('preparation-products/report.json')
        need(products['complete_preparation_snapshot'] is True,
             'pending native source products are not a complete actual preparation snapshot')
        evidence = {name: retain_tree(observation.capture, output / name)
                    for name in ('original-roots', 'source-input', 'preseed', 'preparation', 'preparation-products')}
        original.create(output / 'private-evidence-index.json', encoded(evidence), 0o400)
        observation.capture.read(output / 'private-evidence-index.json')
        diff = original.git(source, 'diff', '--binary', '--no-ext-diff', '--no-textconv', 'HEAD', '--')
        original.create(output / 'actual-source-diff.patch', diff, 0o400)
        observation.capture.read(output / 'actual-source-diff.patch')
        observation.capture.verify()
        after = original.git_identity(source)
        need(after['head'] == observation.identity['head'] and after['tree'] == observation.identity['tree'],
             'pending preparation changed the selected Git commit')
        need(after == products['source_identity_after'],
             'pending source changed after its complete actual product capture')
        need([row['label'] for row in observation.report['commands']] == list(PREPARE_STAGES),
             'pending preparation changed its complete original stage order')
        observation.report.update(passed=True, status='native-source-products-pending-reviewed-commit',
            private_evidence_index=pin(encoded(evidence)), actual_source_diff=pin(diff),
            preparation_products_report=pin((output / 'preparation-products/report.json').read_bytes()))
    except BaseException:
        if observation is not None:
            observation.report['error'] = traceback.format_exc()
            observation.report['incomplete_inner_evidence_terminal_status_not_inferred'] = True
        else:
            original.create(output / 'startup-failure.json', encoded({'passed': False,
                'expected_head': expected_head, 'error': traceback.format_exc(),
                'whole_cold_qualified': False, 'whole_native_delivery_qualified': False}), 0o400)
        raise
    finally:
        if observation is not None:
            observation.report['elapsed_ns'] = time.monotonic_ns() - started
            observation.report['source_after'] = original.git_identity(source)
            observation.save()
    print('TYPED_CURRENT_NATIVE_PREPARATION_PENDING_COMMIT', expected_head,
          pin((output / 'observation.json').read_bytes())['sha256'], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('prepare', 'derive'))
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--expected-head', required=True)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--root-git-source', type=Path)
    for role in ('manifest', 'contract'):
        parser.add_argument('--native-' + role + '-bytes', type=int)
        parser.add_argument('--native-' + role + '-sha256')
    args = parser.parse_args()
    need(sys.flags.isolated == 1 and sys.dont_write_bytecode and sys.flags.optimize == 0,
         'run the complete observer with Python -I -B and assertions enabled')
    need(sys.platform == 'linux' and os.uname().machine == 'x86_64', 'original Linux x86-64 domain required')
    source, output = original.physical(args.source, True), original.physical(args.output)
    need(source == ROOT and re.fullmatch('[0-9a-f]{40}', args.expected_head),
         'exact executing source/head required')
    root_git_source = source if args.root_git_source is None else original.physical(args.root_git_source, True)
    need(not output.exists() and not output.is_symlink()
         and not output.is_relative_to(source) and not source.is_relative_to(output)
         and not output.is_relative_to(root_git_source) and not root_git_source.is_relative_to(output),
         'new development output must not overlap the source or root transport')
    pins = {role: {'bytes': getattr(args, 'native_' + role + '_bytes'),
                   'sha256': getattr(args, 'native_' + role + '_sha256')}
            for role in ('manifest', 'contract')}
    if args.phase == 'prepare':
        need(all(value is None for row in pins.values() for value in row.values()),
             'pending preparation cannot inherit caller product pins')
        prepare(source, args.expected_head, output, root_git_source)
    else:
        derive = derivation_function(pins['manifest'], pins['contract'])
        # The complete original main owns its unchanged argument parser and
        # every stage. Its explicit product pins live only in this invocation's
        # private namespace; no retained module global or old pin is changed.
        prior = sys.argv
        try:
            sys.argv = [str(ROOT / SELF), '--source', str(source), '--expected-head', args.expected_head,
                        '--output', str(output), '--root-git-source', str(root_git_source)]
            derive()
        finally:
            sys.argv = prior


if __name__ == '__main__':
    main()
