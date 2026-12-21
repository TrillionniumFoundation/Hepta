"""Closed v95 observation for the owned-reference CLI builder.

The selector rereads the original current-cold and four-generation evidence.
Observation retains the whole workspace and verifies the original guarded ABI;
it never changes the default boolean/bare compiler observation or admits a
caller-selected offset. No function in this module executes a target image.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = 'hepta.hia.owned-reference-v95-observation.v1'
CAPACITY = 1 << 20
SOURCE = 'examples/hia_bootstrap/owned_reference.hepta'
COMPILER_SOURCE = 'examples/hia_bootstrap/agent_store_compiler_v95.hepta'
COMPILER_SHA256 = 'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'
COMPILER_BYTES = 641344
COMPILER_SOURCE_SHA256 = '4280fe2c1b14ee1345e92dd55927b5f4dc2cca35f34da02cca85832151a61359'
FBASE, FSTRIDE, RUN_FUNCTION = 4096, 320, 3
PARAMETER_TYPES = (6, 7, 7, 7, 7, 7, 7)
MAX_DEPTH, MAX_STACK_BYTES, FRAME_BIAS = 256, 6 << 20, 640
CALL_BUDGET = (MAX_STACK_BYTES << 9) | MAX_DEPTH

# The complete source contract is checked by the original reader. This closed
# subset additionally makes every reader and new builder route explicit in the
# transport descriptor, including the five previously undeclared readers.
READER_FILES = (
    'experiments/hia_compiler_modules_v5_workspace/compile_workspace.py',
    'experiments/hia_compiler_modules_v5_workspace/owned_native.py',
    'experiments/hia_compiler_modules_v5_workspace/owner_build.py',
    'experiments/hia_compiler_modules_v5_workspace/owner_selection.py',
    'experiments/hia_compiler_owners_modular/cold_chain_inputs.py',
    'hepta/__init__.py',
    'hepta/hia_json_decode_native.py',
    'hepta/hia_json_preflight_native.py',
    'hepta/hia_loaded_source.py',
    'hepta/hia_native_admission_io.py',
    'tools/build_hia_json_preflight.py',
    'tools/build_hia_owned_reference_cli.py',
    'tools/generate_hia_owned_reference.py',
    'tools/hia_mcp_author_closure.py',
    'tools/hia_native_adapter_binding.py',
    'tools/hia_native_store_contract.py',
    'tools/hia_owned_reference_compiler_observation.py',
    'tools/hia_owned_reference_syscalls.S',
    'tools/hia_selfhost_child.py',
    'tools/hia_selfhost_compiler_observation.py',
    'tools/hia_selfhost_contract.py',
    'tools/hia_selfhost_limits.py',
    'tools/hia_selfhost_native_observer.py',
    'tools/hia_store_v95_compiler.py',
    'tools/qualify_hia_selfhost.py',
    'tools/qualify_hia_selfhost_cli.py',
    'examples/hia_bootstrap/owned_reference_cli_packer.hepta',
    SOURCE,
    COMPILER_SOURCE,
)


def digest(raw):
    return sha256(raw).hexdigest()


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def closed_layout():
    return {'schema': SCHEMA, 'workspace_bytes': CAPACITY, 'word_bytes': 8,
            'function_base': FBASE, 'function_stride': FSTRIDE, 'maximum_functions': 128,
            'function_count_offset': 1024, 'current_function_count_offset': 64,
            'output_end_offset': 56, 'error_offset': 40, 'output_mode_offset': 232,
            'exports_offset': 640, 'private_function': RUN_FUNCTION,
            'parameter_types': list(PARAMETER_TYPES), 'return_type': 3,
            'frame_bias': FRAME_BIAS, 'maximum_call_depth': MAX_DEPTH,
            'maximum_call_stack_bytes': MAX_STACK_BYTES, 'packed_call_budget': CALL_BUDGET,
            'record_fields': {'start': 0, 'blocks': 16, 'parameters': 24,
                'return_type': 32, 'variables': 40, 'results': 184, 'external_call': 264},
            'compiler_symbols': {'entry': 'f0', 'mutation_wrapper': 'f13',
                'call_graph_checker': 'f12', 'function_record_writer': 'f14',
                'frame_size': 'f15', 'word_reader': 'f37', 'word_writer': 'f36'}}


def guarded_prefix(variables):
    """The original v95 depth/stack guard, probes and saved call budget."""
    if type(variables) is not int or not 0 <= variables <= 2048:
        raise ValueError('v95 function variables exceed the fixed ABI')
    frame_bytes = (variables + 2) * 16 + FRAME_BIAS
    frame_charge = ((frame_bytes + 16) << 9) | 1
    if not 0 < frame_bytes + 16 <= MAX_STACK_BYTES or not 0 < frame_charge <= 0xffffffff:
        raise ValueError('v95 function charge exceeds the original packed budget')
    immediate = struct.pack('<I', frame_charge)
    prefix = (bytes.fromhex('f7c2ff01000074094881fa') + immediate
              + bytes.fromhex('73020f0b4881ea') + immediate + bytes.fromhex('554889e5'))
    remaining = frame_bytes
    while remaining:
        amount = min(remaining, 4096)
        prefix += bytes.fromhex('4881ec') + struct.pack('<I', amount) + bytes.fromhex('488b0424')
        remaining -= amount
    prefix += bytes.fromhex('488955f0488975f8')
    return prefix, frame_bytes, frame_charge


def verify_private_entry(image, workspace):
    """Verify the full guard at the original table entry, never a later offset."""
    refusal = 'native compiler did not emit the expected owned reference entry'
    if type(image) is not bytes or type(workspace) is not bytes or len(workspace) != CAPACITY:
        raise ValueError(refusal)
    word = lambda at: struct.unpack_from('<Q', workspace, at)[0]
    record = FBASE + FSTRIDE * RUN_FUNCTION
    entry, variables = word(record), word(record + 40)
    if (not 0 < word(240) <= entry < len(image) or not RUN_FUNCTION < word(1024) <= 128
            or word(record + 24) != len(PARAMETER_TYPES) or word(record + 32) != 3
            or word(record + 184) != 1 or word(record + 264) != 0
            or tuple(word(record + 48 + i * 8) for i in range(len(PARAMETER_TYPES))) != PARAMETER_TYPES
            or not len(PARAMETER_TYPES) <= variables <= 2048):
        raise ValueError(refusal)
    prefix, frame_bytes, charge = guarded_prefix(variables)
    if image[entry:entry + len(prefix)] != prefix:
        raise ValueError(refusal)
    return entry, {'schema': 'hepta.hia.owned-reference-private-entry.v95',
        'function_index': RUN_FUNCTION, 'function_record_offset': record,
        'parameter_types': list(PARAMETER_TYPES), 'frame_variables': variables,
        'frame_bytes': frame_bytes, 'packed_frame_charge': charge,
        'packed_call_budget': CALL_BUDGET, 'checked_entry_bytes': len(prefix),
        'checked_entry_sha256': digest(prefix)}


def _admit(directory, compiler, cold_report):
    from tools import hia_store_v95_compiler as profile
    from tools.hia_selfhost_compiler_observation import _read

    if (profile.ROOT != ROOT or profile.SOURCE != COMPILER_SOURCE
            or profile.SOURCE_SHA256 != COMPILER_SOURCE_SHA256
            or profile.SUCCESSOR_BYTES != COMPILER_BYTES or profile.SUCCESSOR_SHA256 != COMPILER_SHA256):
        raise ValueError('v95 compiler reader does not describe the fixed source profile')
    selected = profile.admit(directory, compiler, cold_report)
    if (len(selected.image.raw) != COMPILER_BYTES or digest(selected.image.raw) != COMPILER_SHA256
            or selected.image.path != selected.directory / 'G3.image.bin'
            or selected.sources.get(COMPILER_SOURCE) != COMPILER_SOURCE_SHA256
            or any(name not in selected.sources for name in READER_FILES)):
        raise ValueError('v95 compiler or complete reader closure is outside the current cold domain')
    for name in READER_FILES:
        if digest(_read(ROOT / name, 64 << 20)) != selected.sources[name]:
            raise ValueError('v95 compiler reader changed: ' + name)
    selected.recheck()
    return selected


@dataclass(frozen=True)
class V95CompilerSelection:
    directory: Path
    current_cold_compiler: Path
    current_cold_report: Path
    image_path: Path
    image_bytes: bytes
    producer_report_bytes: bytes
    sources_bytes: bytes

    def recheck(self):
        # A dataclass value or cached digest is not admission. Even a manually
        # constructed value must reread the real original producers and cold.
        selected = _admit(self.directory, self.current_cold_compiler, self.current_cold_report)
        if (selected.directory != self.directory or selected.image.path != self.image_path
                or selected.image.raw != self.image_bytes
                or selected.report.raw != self.producer_report_bytes
                or encoded(selected.sources) != self.sources_bytes):
            raise ValueError('v95 compiler selection changed after original admission')
        return selected


def select_compiler(directory, current_cold_compiler, current_cold_report):
    """Select only actual G3 from the original current-cold source reader."""
    directory, compiler, cold = (Path(value).resolve(strict=True)
                                for value in (directory, current_cold_compiler, current_cold_report))
    selected = _admit(directory, compiler, cold)
    return V95CompilerSelection(selected.directory, compiler, cold,
        selected.image.path, selected.image.raw, selected.report.raw, encoded(selected.sources))


def validate_selection(selected, image_format, capacity, workspace_size):
    if type(selected) is not V95CompilerSelection:
        raise ValueError('owned reference requires the explicit current-cold v95 selection')
    if (image_format != 'flat-x86-64' or type(capacity) is not int or capacity != CAPACITY
            or type(workspace_size) is not int or workspace_size != CAPACITY):
        raise ValueError('v95 observation requires the unchanged full flat byte ABI')
    return selected.recheck()


def _definition(selection):
    sources = json.loads(selection.sources_bytes)
    report = json.loads(selection.producer_report_bytes)
    return {'schema': SCHEMA, 'layout': closed_layout(),
        'source_manifest_sha256': digest(selection.sources_bytes),
        'compiler_source_sha256': COMPILER_SOURCE_SHA256,
        'compiler_image_sha256': COMPILER_SHA256, 'compiler_bytes': COMPILER_BYTES,
        'input_source_sha256': sources[SOURCE],
        'reader_sources': {name: sources[name] for name in READER_FILES},
        'producer': {'profile': 'historical-v95-source',
            'report_sha256': digest(selection.producer_report_bytes),
            'cold_input_manifest_sha256': report['cold_input_manifest_sha256'],
            'current_cold_compiler': report['current_cold_compiler'],
            'current_source_manifest_sha256': report['current_source_manifest_sha256'],
            'restores_original_cold_process_custody': False}}


def source_functions(source):
    """Describe the actual source order without emitting or executing code."""
    from hepta.hia_agent_assembly import _parse_assembly_document

    document = _parse_assembly_document(source)
    if document.get('schema') not in {'hepta.hia.program.v8', 'hepta.hia.program.v9'} or document.get('exports'):
        raise ValueError('v95 observation requires the ordinary borrowed owned-reference source')
    functions = document['functions']
    if not RUN_FUNCTION < len(functions) <= 128:
        raise ValueError('v95 observation requires the complete bounded source function inventory')
    private = functions[RUN_FUNCTION]
    if (private['name'] != 'f3' or [value['type'] for value in private['params']] != ['readbuf'] + ['mutbuf'] * 6
            or private['returns'] != ['u32']):
        raise ValueError('owned reference source private ABI differs')
    primitive = {'bool', 'u8', 'u16', 'u32', 'u64', 'i8', 'i16', 'i32', 'i64', 'usize', 'readbuf', 'mutbuf'}
    rows = []
    for function in functions:
        types = [value['type'] for value in function['params']] + function['returns']
        if (not set(function['effects']) <= {'read', 'write', 'trap'}
                or any(type(kind) is not str or kind not in primitive for kind in types)):
            raise ValueError('v95 observation excludes owned resources and external effects')
        rows.append((function['name'], len(function['params']), len(function['blocks']), len(function['returns'])))
    if len({row[0] for row in rows}) != len(rows):
        raise ValueError('v95 observation requires unique source functions')
    return tuple(rows)


@dataclass(frozen=True)
class V95FunctionObservation:
    selection: V95CompilerSelection
    request_bytes: bytes
    functions: tuple
    input_sha256: str

    @property
    def request(self):
        return json.loads(self.request_bytes)


def capture(selection, image_bytes, source, image_format='flat-x86-64'):
    validate_selection(selection, image_format, CAPACITY, CAPACITY)
    from tools.hia_selfhost_compiler_observation import _read

    sources = json.loads(selection.sources_bytes)
    if (type(image_bytes) is not bytes or image_bytes != selection.image_bytes
            or type(source) is not bytes or not 0 < len(source) <= CAPACITY
            or digest(source) != sources[SOURCE] or _read(ROOT / SOURCE, CAPACITY) != source):
        raise ValueError('v95 observation differs from its actual compiler or complete current source')
    return V95FunctionObservation(selection, encoded(_definition(selection)), source_functions(source), digest(source))


def validate_capture(observation, image_bytes, source, image_format, capacity, workspace_size):
    if type(observation) is not V95FunctionObservation:
        raise ValueError('v95 observation requires its explicit captured source profile')
    validate_selection(observation.selection, image_format, capacity, workspace_size)
    from tools.hia_selfhost_compiler_observation import _read

    if (type(image_bytes) is not bytes or image_bytes != observation.selection.image_bytes
            or type(source) is not bytes or not 0 < len(source) <= CAPACITY
            or digest(source) != observation.input_sha256
            or digest(source) != json.loads(observation.selection.sources_bytes)[SOURCE]
            or _read(ROOT / SOURCE, CAPACITY) != source
            or observation.request_bytes != encoded(_definition(observation.selection))
            or observation.functions != source_functions(source)):
        raise ValueError('v95 observation layout, source order or captured identity differs')


def verify_function_records(image, workspace, functions):
    """Check full retained v95 data against independently parsed source order."""
    if type(image) is not bytes or not 0 < len(image) <= CAPACITY or type(workspace) is not bytes or len(workspace) != CAPACITY:
        raise ValueError('v95 observation requires the full image and original workspace')
    word = lambda at: struct.unpack_from('<Q', workspace, at)[0]
    count, size = len(functions), len(image)
    if (not RUN_FUNCTION < count <= 128 or word(1024) != count or word(64) != count
            or word(56) != size or word(40) != 0 or word(232) != 0 or word(640) != 0):
        raise ValueError('v95 compiler counters differ from source order or flat output')
    starts = [word(FBASE + index * FSTRIDE) for index in range(count)]
    ends = [*starts[1:], size]
    rows = []
    for index, ((name, parameters, blocks, returns), start, end) in enumerate(zip(functions, starts, ends, strict=True)):
        base = FBASE + index * FSTRIDE
        variables = word(base + 40)
        prefix, frame_bytes, charge = guarded_prefix(variables)
        if (not 0 < start < end <= size or start + len(prefix) > end
                or variables < parameters or image[start:start + len(prefix)] != prefix
                or (word(base + 24), word(base + 16), word(base + 184)) != (parameters, blocks, returns)):
            raise ValueError('v95 function record or complete guard differs from its source description')
        rows.append({'ordinal': index, 'name': name, 'start': start, 'end': end,
            'bytes': end - start, 'parameters': parameters, 'blocks': blocks, 'results': returns,
            'frame_variables': variables, 'frame_bytes': frame_bytes,
            'packed_frame_charge': charge, 'checked_entry_bytes': len(prefix),
            'checked_entry_sha256': digest(prefix)})
    entry, private = verify_private_entry(image, workspace)
    if functions[RUN_FUNCTION][0] != 'f3' or entry != rows[RUN_FUNCTION]['start']:
        raise ValueError('owned reference private function differs from the original source order')
    return rows, entry, private


def verify(directory, label, observation, result, source, output):
    """Reconcile both original transport formats before any image publication."""
    from tools.hia_selfhost_compiler_observation import CAPTURE_SCHEMA, _read

    if type(observation) is not V95FunctionObservation:
        raise ValueError('v95 observation lacks its captured source and original producers')
    validate_capture(observation, observation.selection.image_bytes, source,
                     'flat-x86-64', CAPACITY, CAPACITY)
    directory = Path(directory)
    request_raw = _read(directory / (label + '.request.json'), CAPACITY)
    request = json.loads(request_raw)
    captured = result.get('compiler_workspace_capture')
    workspace_path = directory / (label + '.compiler-workspace.bin')
    if (encoded(request.get('compiler_function_observation')) != observation.request_bytes
            or request.get('image') != str(observation.selection.image_path)
            or request.get('image_sha256') != COMPILER_SHA256
            or request.get('source_sha256') != observation.input_sha256
            or request.get('format') != 'flat-x86-64'
            or type(request.get('capacity')) is not int or request['capacity'] != CAPACITY
            or type(request.get('workspace_size')) is not int or request['workspace_size'] != CAPACITY
            or type(request.get('workspace_fill')) is not int or request['workspace_fill'] != 0
            or type(captured) is not dict or set(captured) != {'schema', 'path', 'bytes', 'sha256', 'request_sha256'}
            or captured['schema'] != CAPTURE_SCHEMA or captured['path'] != str(workspace_path.resolve())
            or type(captured['bytes']) is not int or captured['bytes'] != CAPACITY
            or captured['request_sha256'] != digest(request_raw)
            or type(output) is not bytes or len(output) != CAPACITY
            or result.get('status') != 'returned' or type(result.get('core_u32')) is not int
            or not 0 < result['core_u32'] <= CAPACITY):
        raise ValueError('v95 observation request or full capture identity differs')
    workspace = _read(workspace_path, CAPACITY)
    if len(workspace) != CAPACITY or digest(workspace) != captured['sha256']:
        raise ValueError('v95 workspace differs from the original transport receipt')
    if result.get('transport') == 'HIA-emitted-static-ELF-observer-v2':
        raw = _read(directory / (label + '.compiler-response.bin'), 3 * CAPACITY + 24)
        boundary = 24 + len(source) + len(output)
        if (len(raw) != boundary + CAPACITY or raw[:8] != b'HIAOBR02'
                or struct.unpack_from('<2Q', raw, 8) != (result['result_u64'], result['native_elapsed_ns'])
                or raw[24:24 + len(source)] != source or raw[24 + len(source):boundary] != output
                or raw[boundary:] != workspace):
            raise ValueError('original native observer response differs from the retained v95 workspace')
    else:
        child = json.loads(_read(directory / (label + '.stdout.log'), CAPACITY))
        if (child.get('compiler_workspace_capture') != captured or child.get('image_sha256') != COMPILER_SHA256
                or child.get('source_sha256') != observation.input_sha256
                or child.get('output_sha256') != digest(output) or child.get('source_unchanged') is not True):
            raise ValueError('original disposable child receipt differs from the retained v95 workspace')
    if _read(directory / (label + '.output.bin'), CAPACITY) != output:
        raise ValueError('v95 compiler output changed before observation publication')
    rows, entry, private = verify_function_records(output[:result['core_u32']], workspace, observation.functions)
    observation.selection.recheck()
    return {**observation.request, 'image_sha256': COMPILER_SHA256,
        'input_sha256': observation.input_sha256, 'output_sha256': digest(output[:result['core_u32']]),
        'workspace_sha256': captured['sha256'], 'request_sha256': digest(request_raw),
        'functions': rows, 'private_entry_offset': entry, 'private_entry': private,
        'fixed_layout_independently_checked': True, 'compiler_admission_authority': False,
        'native_store_qualified': False}
