"""One fixed aggregate-capacity control through the ordinary private backend.

Four ordinary artifact emissions and eight application calls use the original
20+3-second owner and unchanged child. The two source modules total 9243
operations while each remains below 8192. No larger per-module limit, installed
fallback, arbitrary target, retry or whole-language qualification is implied.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
from hashlib import sha256, sha1
import importlib.util
import json
import os
from pathlib import Path
import shutil
import stat
import struct
import sys
import time
import traceback
import types


MIB = 1 << 20
SOURCE_PROFILE_COMMIT = '288d69cc9b49379eaf22ac15d6f748ce190556d2'
EMITTER = {'bytes': 14503, 'sha256': '683076efc1485ee2fe265aacff920a462c19b0285a89c4a071164d393ff0f1c1'}
OWNER = {'bytes': 17601, 'sha256': '36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2'}
CHILD = {'bytes': 11806, 'sha256': 'e10782eb1edc115e50819f1e050fa190748216351158e63e9bf6a7cfd78a6756'}
CALLS = {'bytes': 15655, 'sha256': '60ae72cbc1d43db90ce1f1691198aefa028d2c75f88c25c4c470a3b4799ecdcd'}
FIXTURE_PINS = {
  "capacity_lib.hepta": {
    "bytes": 160309,
    "sha256": "4a033c6ddc0dfbe11a67e73e48b3632186307528783be2227498d34cd8daf721",
    "git_blob": "1fff375230021ac6bad9eb105786f8849d6d8b72"
  },
  "capacity_entry.hepta": {
    "bytes": 161566,
    "sha256": "af9184c4e419fe7fffb39c26de3f731d68a89fb054faceef222dc62713c9b050",
    "git_blob": "1cdd0114e84d4ab845c45551ab947313bb945565"
  },
  "capacity_ref.hepta": {
    "bytes": 709,
    "sha256": "541d9bb55bc08917428d6d43e4da8149b7f1219b8a05dff4454d8a03a606b438",
    "git_blob": "1b78a6e8bd905be40d44b7415e631d9e35a38666"
  },
  "capacity_monolith.hepta": {
    "bytes": 321833,
    "sha256": "c4034e49b5aad52a64ced321c25031860a8cd3ea3b24091b46f079ed0287264c",
    "git_blob": "cb2b365997d0dfd91e167add0b784647dbc60728"
  },
  "capacity_lib.hiacpr": {
    "bytes": 160545,
    "sha256": "7f989c279d76d838f61a174ed04dcb234b2de1f85c43d3160693375998775e6d",
    "git_blob": "a8474e30222c2ec71070836934dd03f435e13cd6"
  },
  "capacity_entry.hiacpr": {
    "bytes": 163200,
    "sha256": "bcdc96b5551bcfee5240341bfd35bbb3720f23a0c298211164ff1ccd33479d3c",
    "git_blob": "309abe39c2d757836087f1dadedad65cb9f8a8c9"
  }
}
VECTORS = [
  {
    "input_u64": "0",
    "input_le_hex": "0000000000000000",
    "expected_u64": "78200",
    "expected_le_hex": "7831010000000000"
  },
  {
    "input_u64": "18446744073709551615",
    "input_le_hex": "ffffffffffffffff",
    "expected_u64": "78199",
    "expected_le_hex": "7731010000000000"
  },
  {
    "input_u64": "9223372036854775808",
    "input_le_hex": "0000000000000080",
    "expected_u64": "9223372036854854008",
    "expected_le_hex": "7831010000000080"
  },
  {
    "input_u64": "81985529216486895",
    "input_le_hex": "efcdab8967452301",
    "expected_u64": "81985529216565095",
    "expected_le_hex": "67ffac8967452301"
  }
]
FIELDS = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
          'st_size', 'st_mtime_ns', 'st_ctime_ns')
FBASE, FSTRIDE, BBASE, BSTRIDE, MBASE = 4096, 320, 45056, 320, 1035264


def need(value, message):
    if not value:
        raise ValueError(message)


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def physical(path):
    info = path.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
         and not any(item.is_symlink() for item in (path, *path.parents)),
         'ordinary single-link file required: ' + str(path))
    return tuple(getattr(info, field) for field in FIELDS)


class Inputs:
    def __init__(self):
        self.rows = {}

    def read(self, path, expected=None):
        path = Path(path)
        need(path.is_absolute() and '..' not in path.parts, 'absolute input path required')
        before = physical(path)
        raw = path.read_bytes()
        need(before == physical(path) and len(raw) == before[6], 'input changed during complete read')
        row = {'path': str(path), **pin(raw), 'physical': dict(zip(FIELDS, before))}
        need(expected is None or all(row[key] == value for key, value in expected.items()),
             'full fixed input pin differs: ' + str(path))
        need(str(path) not in self.rows or self.rows[str(path)] == row,
             'input changed from its first complete read: ' + str(path))
        self.rows[str(path)] = row
        return raw

    def recheck(self):
        for path, expected in tuple(self.rows.items()):
            self.read(Path(path), {key: expected[key] for key in ('bytes', 'sha256', 'git_blob')})


def write(path, raw, readonly=False):
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    if readonly:
        path.chmod(0o400)
    need(path.read_bytes() == raw, 'complete output readback differs')
    return path


def json_write(path, value):
    return write(path, (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n').encode())


def load_emitter(root, watch):
    path = root / 'tools/emit_hia_core_private_backend.py'
    raw = watch.read(path, EMITTER)
    name = '_hia_capacity9243_exact_emitter'
    need(name not in sys.modules, 'capacity emitter namespace occupied')
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        exec(compile(raw, str(path), 'exec', dont_inherit=True), module.__dict__)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return name, module


def data_preflight(builder, inputs, fixtures, watch):
    with builder.dependencies(inputs, native=False) as deps:
        cut, packet = deps.cut, deps.packet
        need((cut.MAX_FUNCTIONS, cut.MAX_BLOCKS, cut.MAX_OPERATIONS, cut.LIMIT,
              packet.FUNCTION_LIMIT, packet.BLOCK_LIMIT, packet.OPERATION_LIMIT,
              packet.LOCAL_VALUE_LIMIT, packet.PACKET_LIMIT, packet.DATA_WORKSPACE_LIMIT)
             == (128, 1536, 8192, MIB, 128, 1536, 8192, 2048, MIB, 8 * MIB),
             'an original source capacity changed')
        raw = {name: watch.read(fixtures / name, wanted) for name, wanted in FIXTURE_PINS.items()}
        imports = tuple(cut.Interface('f' + str(i), 'capacity_lib', 'f' + str(i), ('u64',), 'u64')
                        for i in range(1, 9))
        for name, declarations, exports, counts in (
            ('capacity_lib', (), tuple('f' + str(i) for i in range(1, 9)), (8, 8, 4608)),
            ('capacity_entry', imports, ('f0',), (9, 11, 4635))):
            source = raw[name + '.hepta']
            functions = cut.inspect_source(source, sha256(source).hexdigest(), imports=declarations)
            framed = cut.pack_module(name, functions, declarations, exports)
            need(framed == raw[name + '.hiacpr'], 'whole fixed source packet differs')
            decoded = packet.decode_packet(framed)
            observed = (len(decoded.functions), sum(len(fn.blocks) for fn in decoded.functions),
                        sum(fn.operation_count for fn in decoded.functions))
            need(decoded.source == source and observed == counts, 'whole module source counts differ')
            need(max(fn.distinct_value_names for fn in decoded.functions) == 577,
                 'fixed local-value inventory differs')
        module_packets = tuple(raw[name + '.hiacpr'] for name in ('capacity_lib', 'capacity_entry'))
        graph = packet.resolve_packets(module_packets, entry=('capacity_entry', 'f0'), require_all_reachable=True)
        need((graph.function_count, graph.block_count, graph.operation_count) == (17, 19, 9243)
             and len(graph.reachable_functions) == 17 and len(graph.resolved_imports) == 8,
             'fixed aggregate graph differs')
        reference = packet.inspect_source(raw['capacity_ref.hepta'], 'capacity_ref')
        need(len(reference) == 1 and len(reference[0].blocks) == 3
             and reference[0].operation_count == 13 and not reference[0].calls,
             'fixed small reference differs')
        monolith = raw['capacity_monolith.hepta']
        refusals = []
        for label, operation, error_type, wanted in (
            ('reference-cut', lambda: cut.inspect_source(monolith, sha256(monolith).hexdigest()),
             ValueError, 'source exceeds unchanged compiler capacities'),
            ('independent-packet-reader', lambda: packet.inspect_source(monolith, 'capacity_monolith'),
             packet.PacketError, 'source exceeds unchanged operation or local-value capacity')):
            try:
                operation()
            except error_type as error:
                need(str(error) == wanted, 'single-module refusal reason differs')
                refusals.append({'reader': label, 'reason': str(error)})
            else:
                raise ValueError('single 9243-operation module unexpectedly accepted')
        for vector in VECTORS:
            value, expected = int(vector['input_u64']), int(vector['expected_u64'])
            need(struct.pack('<Q', value).hex() == vector['input_le_hex']
                 and ((value + 78200) & ((1 << 64) - 1)) == expected
                 and struct.pack('<Q', expected).hex() == vector['expected_le_hex'],
                 'fixed unsigned arithmetic oracle differs')
        report = {'schema': 'hia.core-private-capacity-preflight.v1', 'native_calls': 0,
            'module_operations': [4608, 4635], 'aggregate_functions': 17, 'aggregate_blocks': 19,
            'aggregate_operations': 9243, 'all_functions_reachable': True,
            'source_packets': [pin(value) for value in module_packets],
            'original_capacities_unchanged': True, 'monolith_data_refusals': refusals,
            'input_vectors': VECTORS, 'native_capacity_qualified': False}
    return raw, report


def u64(raw, at):
    need(type(at) is int and 0 <= at <= len(raw) - 8, 'workspace field outside complete bytes')
    return struct.unpack_from('<Q', raw, at)[0]


def object_entry_controls(deps, module_raw, object_path, emit_folder, watch):
    """Map every actual function through full producer workspace name slices.

    Offsets come from the retained producer records, never f-number ordinals or
    a raw prefix scan alone. The unchanged independent reader supplies expected
    complete prologues for actual packet-local SSA/type inventories.
    """
    artifact = watch.read(object_path)
    workspace_path = emit_folder / 'records/01-emit-object/workspace.bin'
    workspace = watch.read(workspace_path)
    need(len(workspace) == MIB and u64(workspace, 32) == 0, 'complete object producer workspace differs')
    packet = deps.packet.decode_packet(module_raw)
    obj = deps.elf.decode_private_object(artifact, module_raw)
    source_offset = len(module_raw) - len(packet.source)
    imports = len(packet.imports)
    need(u64(workspace, MBASE + 32) == source_offset
         and u64(workspace, MBASE + 16) == imports
         and u64(workspace, 64) == imports + len(packet.functions)
         and u64(workspace, 80) == sum(len(fn.blocks) for fn in packet.functions),
         'workspace complete source inventory differs from packet')
    text = next(section for section in obj.sections if section.name == '.text')
    need(text.offset == 64 and text.offset + text.size <= len(artifact), 'canonical object text differs')
    rows = []
    for index, function in enumerate(packet.functions, imports):
        at = FBASE + index * FSTRIDE
        name_at, name_size = u64(workspace, at + 240), u64(workspace, at + 248)
        need(source_offset <= name_at and 0 < name_size <= len(module_raw) - name_at
             and module_raw[name_at:name_at + name_size] == function.name.encode('ascii'),
             'workspace function name slice differs from exact source')
        start, first_block = u64(workspace, at), u64(workspace, at + 8)
        need(u64(workspace, at + 16) == len(function.blocks)
             and u64(workspace, at + 24) == len(function.parameters)
             and u64(workspace, at + 40) + 1 == function.distinct_value_names
             and u64(workspace, at + 264) == 0 and function.entry == function.blocks[0].name,
             'workspace function/entry/local-value record differs')
        types_ = tuple(u64(workspace, at + 48 + i * 8) for i in range(len(function.parameters)))
        need(types_ == tuple(deps.packet.TYPE_NUMBERS[typ] for _, typ in function.parameters),
             'workspace logical parameter types differ')
        prefix, frame, cost = deps.elf._entry_prefix(function)
        need(16 <= frame <= 33424 and frame == (function.distinct_value_names + 1) * 16 + 640
             and cost == (frame + 16) * 512 + 1,
             'actual source-count-derived frame exceeds the original domain')
        need(text.offset <= start <= text.offset + text.size - len(prefix)
             and artifact[start:start + len(prefix)] == prefix
             and u64(workspace, BBASE + first_block * BSTRIDE) == start + len(prefix),
             'actual complete guard/push/probes/slots prefix differs')
        rows.append({'module': packet.module, 'name': function.name, 'function_record': index,
            'object_offset': start, 'text_offset': start - text.offset,
            'local_values': function.distinct_value_names, 'frame_bytes': frame,
            'packed_frame_cost': cost, 'complete_prefix_bytes': len(prefix),
            'complete_prefix_hex': prefix.hex(), 'first_block': first_block})
    starts = [row['object_offset'] for row in rows]
    need(starts == sorted(set(starts)) and starts[0] == text.offset,
         'complete function entry ordering differs')
    marker = bytes.fromhex('f7c2ff01000074094881fa')
    observed, at = [], text.offset
    while True:
        at = artifact.find(marker, at, text.offset + text.size)
        if at < 0:
            break
        observed.append(at)
        at += 1
    need(observed == starts, 'prefix scan and independently mapped complete entry table differ')
    exports = {row.local_name: row for row in obj.exports}
    for row in rows:
        if row['name'] in exports:
            symbol = exports[row['name']]
            need(symbol.text_offset == row['text_offset'] and symbol.frame_bytes == row['frame_bytes']
                 and symbol.packed_frame_cost == row['packed_frame_cost'],
                 'exported ELF symbol disagrees with actual workspace entry')
    return {'module': packet.module, 'object': pin(artifact), 'workspace': pin(workspace),
            'entry_count': len(rows), 'entries': rows, 'all_complete_prefixes_equal': True,
            'all_machine_instructions_decoded': False, 'source_to_ISA_refinement_proved': False}


def run(args):
    root, bundle, fixtures, output = (Path(value).absolute()
        for value in (args.source_root, args.bundle, args.fixtures, args.output))
    need(all('..' not in value.parts for value in (root, bundle, fixtures, output)), 'parent traversal forbidden')
    need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode, 'run with Python -I -S -B')
    need(not any(key.startswith(('HEPTA', 'HIA')) for key in os.environ),
         'no product environment selectors are allowed')
    need(output.parent.is_dir() and not output.exists() and not any(
         value.is_symlink() for value in (output, *output.parents)), 'new ordinary output directory required')
    need(shutil.disk_usage(output.parent).free >= 256 * MIB,
         'unit needs 256 MiB free to retain every original output and workspace')
    output.mkdir(mode=0o700)
    (output / 'construction').mkdir(mode=0o700)
    applications = output / 'applications'
    applications.mkdir(mode=0o700)
    (applications / 'artifacts').mkdir(mode=0o700)
    watch, namespace, calls = Inputs(), None, None
    started, constructions, application_rows = time.monotonic_ns(), [], []
    result = {'schema': 'hia.core-private-capacity-result.v1', 'passed': False,
        'status': 'FAILED_CAPACITY_UNIT', 'profile_source_commit': SOURCE_PROFILE_COMMIT,
        'no_retries': True, 'maximum_native_call_attempts': 12,
        'planned_construction_calls': 4, 'planned_application_calls': 8,
        'ordinary_owner_seconds_per_call': 20, 'cleanup_seconds_per_call': 3,
        'native_cpu_seconds_per_call': 10, 'native_address_bytes': 256 * MIB,
        'native_stack_bytes': 8 * MIB, 'source_to_ISA_refinement_proved': False,
        'whole_language_qualified': False, 'whole_cold_qualification': False,
        'other_architectures_qualified': False, 'arbitrary_pointer_ownership_proved': False,
        'construction': constructions, 'applications': application_rows}
    try:
        watch.read(Path(__file__).absolute())
        namespace, emitter = load_emitter(root, watch)
        with emitter.checked_consumer(root) as consumer:
            checked = consumer.check_bundle(root, bundle)
            need(checked['status'] == 'BOUND_DATA_ONLY' and checked['portable_files'] == 18
                 and checked['portable_bytes'] == 7131808, 'fixed full bundle inventory differs')
            checked['builder'] = {'bytes': consumer.BUILDER_BYTES, 'sha256': consumer.BUILDER_SHA256}
            with consumer.checked_builder(root) as builder:
                profile_raw = watch.read(root / builder.PROFILE_PATH)
                need(sha256(profile_raw).hexdigest() == builder.PROFILE_SHA256, 'fixed profile differs')
                profile = builder.unique_json(profile_raw)
                inputs = {row['path']: builder.bind(root / row['path'],
                          {key: row[key] for key in ('bytes', 'sha256')}) for row in profile['inputs']}
                for relative, value in inputs.items():
                    watch.read(root / relative, builder.pin(value.raw))
                watch.read(root / 'tools/hia_selfhost_process_owner.py', OWNER)
                watch.read(root / 'tools/hia_core_private_module_child.py', CHILD)
                watch.read(root / 'tools/qualify_hia_core_private_modules.py', CALLS)
                watch.read(root / 'tools/check_hia_core_private_backend_bundle.py',
                           {'bytes': emitter.CHECKER_BYTES, 'sha256': emitter.CHECKER_SHA256})
                watch.read(root / 'tools/build_hia_core_private_backend.py', checked['builder'])
                manifest_raw = watch.read(bundle / 'manifest.json', checked['manifest'])
                manifest = builder.unique_json(manifest_raw)
                for relative, wanted in manifest['files'].items():
                    watch.read(bundle / relative, {key: wanted[key] for key in ('bytes', 'sha256')})
                fixture_raw, preflight = data_preflight(builder, inputs, fixtures, watch)
                json_write(output / 'PREFLIGHT.json', {**preflight, 'bundle': checked})
                with builder.dependencies(inputs, native=True) as deps:
                    calls = deps.calls
                    # Only the original positive helpers are reused. Its old
                    # qualification main and authorization-plan parser are not called.
                    calls.MAX_NATIVE_CALLS = 8
                    calls.OUT, calls.SOURCE_ROOT = applications, root
                    calls.owner, calls.cut, calls.packet = deps.owner, deps.cut, deps.packet
                    calls.elf, calls.image_reader = deps.elf, deps.image
                    calls.modules = {name: fixture_raw[name + '.hiacpr']
                                     for name in ('capacity_lib', 'capacity_entry')}

                    def construction(label, operation, source_path, source_modules=()):
                        need(len(constructions) < 4, 'fixed construction call count exceeded')
                        watch.recheck()
                        destination = output / 'construction' / label
                        operation_args = types.SimpleNamespace(operation=operation, bundle=bundle,
                            input=source_path, module_packet=list(source_modules), output=destination)
                        prepared = emitter.prepare(builder, root, operation_args, checked)
                        row = {'label': label, 'operation': operation, 'stage': 'prepared',
                               'native_call_attempts': None, 'passed': False,
                               'source': builder.pin(prepared.source.raw)}
                        constructions.append(row)
                        row['stage'] = 'emitting'
                        emitted = emitter.emit(builder, prepared)
                        row.update(stage='returned', result=emitted,
                                   native_call_attempts=emitted['native_calls_started'])
                        need(emitted['passed'] is True and emitted['native_calls_started'] == 1
                             and emitted['native_calls_passed'] == 1
                             and emitted['all_complete_inputs_stable'] is True,
                             'ordinary fixed artifact emission failed')
                        artifact = destination / 'artifact.bin'
                        watch.read(artifact, emitted['artifact_identity'])
                        row.update(passed=True, artifact=str(artifact))
                        watch.recheck()
                        return artifact, destination

                    library, library_folder = construction('01-library-object', 'object',
                                                            fixtures / 'capacity_lib.hiacpr')
                    entry, entry_folder = construction('02-entry-object', 'object',
                                                        fixtures / 'capacity_entry.hiacpr')
                    frames = [
                        object_entry_controls(deps, calls.modules['capacity_lib'], library, library_folder, watch),
                        object_entry_controls(deps, calls.modules['capacity_entry'], entry, entry_folder, watch)]
                    need(sum(row['entry_count'] for row in frames) == 17,
                         'complete actual function-entry coverage differs')
                    json_write(output / 'ALL_FUNCTION_PREFIXES.json', frames)
                    link_raw = calls.link_packet((('capacity_lib', library), ('capacity_entry', entry)),
                                                 'capacity_entry')
                    link_path = write(output / 'capacity-link.packet', link_raw, readonly=True)
                    watch.read(link_path)
                    linked, _ = construction('03-linked-image', 'link', link_path,
                        (fixtures / 'capacity_lib.hiacpr', fixtures / 'capacity_entry.hiacpr'))
                    reference, _ = construction('04-small-reference', 'assemble', fixtures / 'capacity_ref.hepta')
                    linked_raw = watch.read(linked)
                    admitted = deps.image.decode_private_image(linked_raw, link_raw,
                        (calls.modules['capacity_lib'], calls.modules['capacity_entry']))
                    signature = admitted.entry_signature
                    need(signature.module == 'capacity_entry' and signature.symbol == 'f0'
                         and signature.parameters == ('readbuf', 'mutbuf', 'mutbuf')
                         and signature.result == 'u32' and signature.effects == 14
                         and admitted.initial_live_budget == 3221225728,
                         'derived application entry does not match the fixed ABI')
                    calls.PRIVATE_BINDINGS[str(linked)] = (
                        link_raw, (calls.modules['capacity_lib'], calls.modules['capacity_entry']))
                    pair_rows = []
                    for vector_index, vector in enumerate(VECTORS):
                        source = bytes.fromhex(vector['input_le_hex'])
                        expected = bytes.fromhex(vector['expected_le_hex'])
                        wanted_output = expected + bytes([165]) * (MIB - 8)
                        observed_outputs = []
                        for kind, target, child_profile in (
                            ('linked', linked, 'private-core'), ('reference', reference, 'bootstrap-flat')):
                            need(len(application_rows) < 8, 'fixed application count exceeded')
                            label = 'vector-%d-%s' % (vector_index, kind)
                            row = {'label': label, 'kind': kind, 'vector_index': vector_index,
                                   'passed': False, 'stage': 'requesting'}
                            application_rows.append(row)
                            watch.recheck()
                            artifact = calls.invoke(label, target, source, child_profile)
                            row['stage'] = 'returned'
                            number = len(calls.CASES)
                            case = applications / ('%02d-' % number + label)
                            actual = calls.read(case / 'output.bin')
                            workspace = calls.read(case / 'workspace.bin')
                            record = json.loads(calls.read(case / 'stdout.log'))
                            need(calls.read(artifact) == expected and record['result_u64'] == 8
                                 and len(actual) == len(workspace) == MIB
                                 and actual == wanted_output and workspace == bytes(MIB),
                                 'full output, return size, untouched tail or workspace differs')
                            need(record['source_unchanged'] is True and record['image_unchanged'] is True
                                 and record['input_files_unchanged'] is True
                                 and record['zero_length_sentinels_unchanged'] is True
                                 and record['forbidden_project_modules_loaded'] == []
                                 and record['private_result_word1'] == (0 if kind == 'linked' else None)
                                 and record['budget'] == 3221225728
                                 and record['limits'] == {'cpu_seconds': 10, 'address_bytes': 256 * MIB,
                                     'stack_bytes': 8 * MIB, 'core_dumpable': False, 'file_bytes': 16 * MIB},
                                 'original child complete ABI/canary/input/limit checks differ')
                            row.update(passed=True, return_bytes=8, input=pin(source), result=pin(expected),
                                output=pin(actual), workspace=pin(workspace),
                                native_elapsed_ns=record['native_elapsed_ns'],
                                full_output_tail_unchanged=True, full_workspace_unchanged=True,
                                child_source_code_slots_and_result_canaries_checked=True)
                            observed_outputs.append(actual)
                            watch.recheck()
                        need(observed_outputs[0] == observed_outputs[1], 'full linked/reference outputs differ')
                        pair_rows.append({'vector_index': vector_index, **vector,
                                          'whole_one_MiB_outputs_equal': True})
                    need(len(constructions) == 4 and len(calls.CASES) == len(application_rows) == 8
                         and all(row['passed'] for row in constructions + application_rows),
                         'fixed twelve actual native calls did not all succeed')
                    for path, wanted in tuple(calls.SEEN.items()):
                        calls.read(Path(path), wanted)
                    json_write(applications / 'INPUTS.private.json', calls.SEEN)
                    json_write(applications / 'CALLS.json', calls.CASES)
                    json_write(output / 'APPLICATION_PAIRS.json', pair_rows)
                    result.update(passed=True, status='PASS_FIXED_CAPACITY9243_NATIVE_UNIT',
                        aggregate_operations=9243, module_operations=[4608, 4635],
                        all_seventeen_functions_reachable=True, all_seventeen_actual_prefixes_checked=True,
                        maximum_actual_frame_bytes=max(row['frame_bytes'] for group in frames for row in group['entries']),
                        original_per_module_limits_unchanged=True,
                        aggregate_capacity_demonstrated_for_fixed_fixture=True,
                        four_application_pairs_passed=True,
                        native_call_attempts_confirmed=12,
                        new_application_images_executed=True,
                        artifacts={'library_object': pin(watch.read(library)),
                            'entry_object': pin(watch.read(entry)), 'linked_image': pin(linked_raw),
                            'reference_flat': pin(watch.read(reference)), 'link_packet': pin(link_raw)})
                for value in inputs.values():
                    value.recheck()
    except BaseException:
        result['error'] = traceback.format_exc()
    finally:
        stable = False
        try:
            watch.recheck()
            if calls is not None:
                for path, wanted in tuple(calls.SEEN.items()):
                    calls.read(Path(path), wanted)
            stable = True
        except BaseException:
            result['postflight_error'] = traceback.format_exc()
        result.update(all_complete_inputs_stable=stable, input_files=len(watch.rows),
                      input_bytes=sum(row['bytes'] for row in watch.rows.values()),
                      elapsed_ns=time.monotonic_ns() - started,
                      construction_calls_recorded=sum(row['native_call_attempts'] or 0 for row in constructions),
                      application_calls_recorded=len(calls.CASES) if calls is not None else 0,
                      completed_construction_results=sum(row['stage'] == 'returned' for row in constructions))
        result['passed'] = bool(result['passed'] and stable)
        if not result['passed']:
            result['status'] = 'FAILED_CAPACITY_UNIT'
        # A missing result from an emitting stage leaves its call count unknown;
        # it is never reconstructed as zero and the unit is never retried here.
        result['unconfirmed_construction_call_count'] = any(row['stage'] == 'emitting' for row in constructions)
        result['unconfirmed_application_call_count'] = any(row['stage'] == 'requesting' for row in application_rows)
        json_write(output / 'INPUTS.private.json', list(watch.rows.values()))
        if calls is not None and not (applications / 'INPUTS.private.json').exists():
            json_write(applications / 'INPUTS.private.json', calls.SEEN)
        if calls is not None and not (applications / 'CALLS.json').exists():
            json_write(applications / 'CALLS.json', calls.CASES)
        json_write(output / 'RESULT.json', result)
        if namespace is not None:
            sys.modules.pop(namespace, None)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, default=Path(__file__).absolute().parents[1])
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--fixtures', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = run(args)
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(json.dumps({'schema': 'hia.core-private-capacity-preflight-error.v1',
                          'error': str(error), 'native_call_count': None}), file=sys.stderr)
        return 1
    print(json.dumps({key: result[key] for key in ('passed', 'status',
        'construction_calls_recorded', 'application_calls_recorded',
        'all_complete_inputs_stable')}, sort_keys=True), flush=True)
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
