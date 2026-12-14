"""Original f36/f37 semantics and opt-in owned mutable borrowed v2 controls.

Source controls use the actual compiler's immutable function bodies and the
ordinary Core VM. Native controls need a fresh matching complete-source cold
report and evidence directory. They do not execute an ELF OS entry, select a
default MCP producer, or establish general resource/CFG compiler closure.
"""
from __future__ import annotations

import copy
import ctypes
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import signal
import stat
import sys
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_module_graph_native import WORKSPACE_SCHEMA
from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_program_runtime import HIAProgramTrap, _Machine, _Owner, _View

ROOT = Path(__file__).resolve().parents[1]
MASK = (1 << 64) - 1
MEMORY_AUTHORITY = 'owned-exclusive-mutbuf.v1'
PROFILE = 'hia.borrowed-write-u64-slots.v2-linux-x86_64'
# Same historical whole compiler and spans; current compiler generation is independent.
COMPILER_PATH = 'tests/fixtures/hia_selfhost_afe63724.hepta'
COMPILER_BYTES = 466227
COMPILER_SHA256 = 'afe63724c1df9cd8aeccdac8909c345ce2fd589815a8aea563cec45e96773b76'
ORIGINAL_FUNCTION_SHA256 = {
    'f36': '89966ad4a14411c6deffc2fe32fba4941f3bb02ef4c8230d16ce79b1b656f606',
    'f37': '3898922bbb7b9025a33deaae6b28c367151a04a79f3ee395c94b695fb2c14b99',
}
OWNED_ADAPTER = ROOT / 'tests/hia_borrowed_write_owned_adapter.py'
ADAPTER_SOURCE_PATHS = (
    'hepta/hia_json_preflight_native.py',
    'hepta/hia_borrowed_modules.py',
    'hepta/hia_borrowed_write_native.py',
    'hepta/hia_borrowed_write_modules.py',
    'tests/hia_borrowed_write_owned_adapter.py',
)
CANARY_BEFORE, CANARY_AFTER = b'\xa7' * 16, b'\x7a' * 16
FULL_WORD_VALUES = (
    0, 1, 0xff, 0x100, 0x0000000100000000, 0x7fffffffffffffff,
    0x8000000000000000, 0x8000000000000001, 0x0123456789abcdef,
    0xfedcba9876543210, 0xaaaaaaaa55555555, MASK,
)
SOURCE_WORD_VALUES = tuple(dict.fromkeys((*FULL_WORD_VALUES, *(1 << bit for bit in range(64)))))


def original_word_core():
    """Extract exact spans, without renaming instructions or admitting exports."""
    raw = (ROOT / COMPILER_PATH).read_bytes()
    if len(raw) != COMPILER_BYTES or sha256(raw).hexdigest() != COMPILER_SHA256:
        raise AssertionError('the exact original compiler source changed')
    spans = {}
    for name, digest in ORIGINAL_FUNCTION_SHA256.items():
        matches = list(re.finditer(rb'(?ms)^fn ' + name.encode() + rb'\([^\n]*\n.*?^end\n', raw))
        if len(matches) != 1 or sha256(matches[0].group()).hexdigest() != digest:
            raise AssertionError('the original word function span changed: ' + name)
        spans[name] = matches[0].group()
    core = assemble_program(
        b'hia-asm.v1 hepta.hia.program.v8 original_word_semantics\n'
        + spans['f36'] + spans['f37'])
    return core, spans


def word_store_oracle(buffer, offset, value):
    """Independent byte order oracle; first fault preserves only earlier stores."""
    if type(buffer) is not bytes or type(offset) is not int or type(value) is not int:
        raise TypeError('explicit immutable bytes and integer arguments required')
    if not 0 <= offset <= MASK or not 0 <= value <= MASK:
        raise ValueError('u64 inputs required')
    after = bytearray(buffer)
    for byte_index in range(8):
        address = (offset + byte_index) & MASK
        if address >= len(after):
            return 'bounds', bytes(after)
        after[address] = (value >> (8 * byte_index)) & 0xff
    return None, bytes(after)


def reference_call(checked, entry, buffer, scalars, *, mutable=True):
    """Defined traps are returned; budgets and invariant errors remain failures."""
    owner = _Owner(-1, bytearray(buffer))
    machine = _Machine(checked, 2000000, 16 << 20, None, 256)
    fn = next(fn for fn in checked.as_dict()['functions'] if fn['name'] == entry)
    try:
        values = machine.invoke(fn, [_View(owner, mutable), *scalars])
    except HIAProgramTrap as exc:
        return {'trap': exc.code, 'values': None, 'after': bytes(owner.data),
                'steps': machine.steps}
    return {'trap': None, 'values': values, 'after': bytes(owner.data),
            'steps': machine.steps}


def cast_and_shift_core():
    # This fixture intentionally lacks f36's "& 255": u64 -> u8 must itself wrap.
    # The store precedes the checked shift, so shift overflow retains that write.
    return assemble_program(
        b'hia-asm.v1 hepta.hia.program.v8 mutable_cast_and_shift\n'
        b'fn store_then_shift(buf:mutbuf,value:u64,amount:u64) -> (u64) effects(trap,write,read) entry(b0)\n'
        b'block b0(buf:mutbuf,value:u64,amount:u64)\n'
        b'  zero:u64 = const() {"value":0}\n'
        b'  index:usize = int.cast(zero) {"mode":"wrap"}\n'
        b'  low:u8 = int.cast(value) {"mode":"wrap"}\n'
        b'  _ = buffer.store(buf,index,low)\n'
        b'  answer:u64 = int.shr.checked(value,amount)\n'
        b'  ret(answer)\n'
        b'end\n')


def single_module_workspace(checked, module_name, entry):
    core = checked.as_dict()
    core['module'] = module_name
    if 'exports' in core:
        raise AssertionError('internal Core cannot carry scalar public exports')
    return {'schema': WORKSPACE_SCHEMA, 'entry': module_name,
            'modules': [{'core': core, 'exports': [entry], 'imports': []}]}


def recursion_refusal_workspace(*, cross_module):
    """Well-typed private calls; native compile/graph must refuse, never execute."""
    checked = assemble_program(
        b'hia-asm.v1 hepta.hia.program.v8 cycle_fixture\n'
        b'fn cycle_a(buf:mutbuf,x:u64) -> (u64) effects(read,write,trap) entry(b0)\n'
        b'block b0(buf:mutbuf,x:u64)\n'
        b'  answer:u64 = call(buf,x) {"function":"cycle_b"}\n'
        b'  ret(answer)\n'
        b'end\n'
        b'fn cycle_b(buf:mutbuf,x:u64) -> (u64) effects(read,write,trap) entry(b0)\n'
        b'block b0(buf:mutbuf,x:u64)\n'
        b'  answer:u64 = call(buf,x) {"function":"cycle_a"}\n'
        b'  ret(answer)\n'
        b'end\n')
    functions = checked.as_dict()['functions']
    if not cross_module:
        workspace = single_module_workspace(checked, 'cycle_local', 'cycle_a')
    else:
        workspace = {
            'schema': WORKSPACE_SCHEMA, 'entry': 'cycle_a_module',
            'modules': [
                {'core': {'schema': 'hepta.hia.program.v8', 'module': 'cycle_a_module',
                          'functions': [copy.deepcopy(functions[0])]},
                 'exports': ['cycle_a'],
                 'imports': [{'alias': 'cycle_b', 'module': 'cycle_b_module', 'symbol': 'cycle_b'}]},
                {'core': {'schema': 'hepta.hia.program.v8', 'module': 'cycle_b_module',
                          'functions': [copy.deepcopy(functions[1])]},
                 'exports': ['cycle_b'],
                 'imports': [{'alias': 'cycle_a', 'module': 'cycle_a_module', 'symbol': 'cycle_a'}]},
            ],
        }
    return checked, workspace


class MutableBorrowedSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original, cls.spans = original_word_core()

    def test_original_word_bodies_are_private_verified_core_not_new_language(self):
        document = self.original.as_dict()
        self.assertNotIn('exports', document)
        self.assertEqual([fn['name'] for fn in document['functions']], ['f36', 'f37'])
        expected = {'f36': (['mutbuf', 'u64', 'u64'], 62, 8, 0),
                    'f37': (['mutbuf', 'u64'], 59, 0, 8)}
        for fn in document['functions']:
            types, operations, stores, loads = expected[fn['name']]
            self.assertEqual([param['type'] for param in fn['params']], types)
            self.assertEqual(fn['returns'], ['u64'])
            self.assertEqual(fn['effects'], ['read', 'write', 'trap'])
            self.assertEqual(len(fn['blocks']), 1)
            block = fn['blocks'][0]
            self.assertEqual(block['id'], fn['entry'])
            self.assertEqual(block['params'], fn['params'])
            self.assertEqual(len(block['ops']), operations)
            self.assertEqual(sum(op['op'] == 'buffer.store' for op in block['ops']), stores)
            self.assertEqual(sum(op['op'] == 'buffer.load' for op in block['ops']), loads)
            for op in block['ops']:
                if op['op'] == 'buffer.store':
                    self.assertEqual(op['out'], [])
            self.assertEqual(sha256(self.spans[fn['name']]).hexdigest(),
                             ORIGINAL_FUNCTION_SHA256[fn['name']])
        for name in ('f36', 'f37'):
            bad = copy.deepcopy(document)
            bad['exports'] = [name]
            with self.subTest(public_export=name), self.assertRaisesRegex(
                    HIAProgramRejected, 'public exports cannot carry resource descriptors'):
                verify_program(bad)

    def test_reference_all_bit_positions_little_endian_and_unaligned_roundtrip(self):
        self.assertEqual((0xfedcba9876543210).to_bytes(8, 'little'),
                         b'\x10\x32\x54\x76\x98\xba\xdc\xfe')
        for offset in (0, 1, 7, 16):
            for value in SOURCE_WORD_VALUES:
                with self.subTest(offset=offset, value=hex(value)):
                    initial = bytes((index * 29 + 0x53) & 0xff for index in range(offset + 11))
                    trap, after = word_store_oracle(initial, offset, value)
                    self.assertIsNone(trap)
                    wrote = reference_call(self.original, 'f36', initial, [offset, value])
                    self.assertEqual((wrote['trap'], wrote['values'], wrote['after']),
                                     (None, [0], after))
                    self.assertEqual(after[offset:offset + 8], value.to_bytes(8, 'little'))
                    self.assertEqual(after[:offset], initial[:offset])
                    self.assertEqual(after[offset + 8:], initial[offset + 8:])
                    read = reference_call(self.original, 'f37', after, [offset])
                    self.assertEqual((read['trap'], read['values'], read['after']),
                                     (None, [value], after))

    def test_reference_first_fault_keeps_exact_prefix_and_never_wraps_past_it(self):
        value = 0xfedcba9876543210
        # Every possible short prefix, including zero writes at the first fault.
        for prefix in range(8):
            initial = b'\x59' * prefix
            trap, after = word_store_oracle(initial, 0, value)
            self.assertEqual((trap, after), ('bounds', value.to_bytes(8, 'little')[:prefix]))
            observed = reference_call(self.original, 'f36', initial, [0, value])
            self.assertEqual((observed['trap'], observed['after']), (trap, after))
        for offset in (1, 7, 8, 9, 1 << 63, MASK - 7, MASK - 1, MASK):
            with self.subTest(offset=offset):
                initial = b'\xc9' * 8
                trap, after = word_store_oracle(initial, offset, value)
                observed = reference_call(self.original, 'f36', initial, [offset, value])
                self.assertEqual((observed['trap'], observed['after']), (trap, after))
                if offset >= len(initial):
                    self.assertEqual(after, initial)
                # A failing high first address cannot authorize later wrapped writes.
                if offset >= MASK - 7:
                    self.assertEqual(observed['trap'], 'bounds')
                    self.assertEqual(observed['after'], initial)
                read = reference_call(self.original, 'f37', initial, [offset])
                self.assertEqual(read['trap'], 'bounds')
                self.assertEqual(read['after'], initial)

    def test_wrapping_cast_and_checked_right_shift_have_distinct_trap_order(self):
        checked = cast_and_shift_core()
        for value, amount, result in ((MASK, 0, MASK), (MASK, 63, 1),
                                      (1 << 63, 63, 1), (MASK >> 1, 63, 0),
                                      (0x123456789abcdef0, 8, 0x00123456789abcde)):
            actual = reference_call(checked, 'store_then_shift', b'\x3d\x84', [value, amount])
            self.assertEqual((actual['trap'], actual['values'], actual['after']),
                             (None, [result], bytes([value & 0xff, 0x84])))
        for amount in (64, 65, MASK):
            actual = reference_call(checked, 'store_then_shift', b'\x3d\x84', [MASK, amount])
            self.assertEqual((actual['trap'], actual['after']), ('overflow', b'\xff\x84'))
        empty = reference_call(checked, 'store_then_shift', b'', [MASK, 64])
        self.assertEqual((empty['trap'], empty['after']), ('bounds', b''))

    def test_readonly_original_v1_and_effect_guards_stay_closed(self):
        owner = _Owner(-1, bytearray(b'\x5a' * 8))
        machine = _Machine(self.original, 2000000, 16 << 20, None, 256)
        with self.assertRaisesRegex(HIAProgramRejected, 'write through non-mutable view'):
            machine.invoke(machine.functions['f36'], [_View(owner, False), 0, MASK])
        self.assertEqual(bytes(owner.data), b'\x5a' * 8)
        from hepta.hia_borrowed_modules import _finite_borrowed_source
        with self.assertRaises(ValueError):
            _finite_borrowed_source(self.original)
        with self.assertRaises(ValueError):
            _finite_borrowed_source(cast_and_shift_core())
        good = self.original.as_dict()
        good['functions'][0]['effects'] = ['trap', 'write', 'read']
        verify_program(good)
        for effects in (['read', 'write', 'trap', 'read'],
                        ['read', 'write', 'unknown_effect']):
            bad = self.original.as_dict()
            bad['functions'][0]['effects'] = effects
            with self.subTest(effects=effects), self.assertRaises(HIAProgramRejected):
                verify_program(bad)

    def test_memory_authority_is_explicit_and_rejected_before_graph_or_images(self):
        from hepta.hia_borrowed_write_modules import build_borrowed_write_workspace
        from hepta.hia_core_module_graph_native import NativeCoreModuleGraph
        from hepta.hia_borrowed_write_native import (
            BorrowedWriteImageSelection, PROFILE as current_profile,
            INPUT_SCHEMA, MAGIC, ELF_FLAGS, ABI_BYTES)
        self.assertEqual(current_profile, PROFILE)
        self.assertEqual(INPUT_SCHEMA, 'hepta.hia.borrow-json.v2')
        self.assertEqual(MAGIC, int.from_bytes(b'HIABORW2', 'little'))
        self.assertEqual(ELF_FLAGS, int.from_bytes(b'HBW2', 'little'))
        self.assertEqual(ABI_BYTES, 256)
        workspace = single_module_workspace(self.original, 'word_private', 'f36')
        destination = ROOT / 'not-created-mutable-authority-test'
        self.assertFalse(destination.exists())
        options = {role + suffix: None for role in ('graph', 'object', 'linker', 'frontend')
                   for suffix in ('_manifest', '_manifest_sha256')}
        with patch.object(NativeCoreModuleGraph, 'run',
                          side_effect=AssertionError('graph reached before authority rejection')), \
                patch.object(BorrowedWriteImageSelection, '__init__',
                             side_effect=AssertionError('byte owner reached before authority rejection')):
            for authority in (None, '', 'readonly', 'borrowed-readonly-mutbuf.v1',
                              'owned-exclusive-mutbuf.v0', 'unknown', True, 1):
                with self.subTest(authority=authority), self.assertRaisesRegex(
                        ValueError, 'authority'):
                    build_borrowed_write_workspace(workspace, destination, entry='f36',
                        memory_authority=authority, **options)
        self.assertFalse(destination.exists())
        from hepta.hia_borrowed_write_modules import _finite_borrowed_write_source
        self.assertEqual(_finite_borrowed_write_source(self.original), self.original.as_dict())
        reordered = self.original.as_dict()
        reordered['functions'][0]['effects'] = ['trap', 'write', 'read']
        _finite_borrowed_write_source(verify_program(reordered))
        for effects in (['read', 'trap'], ['read', 'write', 'trap', 'alloc']):
            changed = self.original.as_dict()
            # Read-only f37 can verify with fewer effects; v2 still requires mask14.
            changed['functions'] = [changed['functions'][1]]
            changed['functions'][0]['effects'] = effects
            admitted = verify_program(changed)
            with self.subTest(profile_effects=effects), self.assertRaises(ValueError):
                _finite_borrowed_write_source(admitted)
        two_mutable = assemble_program(
            b'hia-asm.v1 hepta.hia.program.v8 forbidden_two_resources\n'
            b'fn two_resources(a:mutbuf,b:mutbuf,x:u64) -> (u64) effects(read,write,trap) entry(b0)\n'
            b'block b0(a:mutbuf,b:mutbuf,x:u64)\n'
            b'  ret(x)\n'
            b'end\n')
        with self.assertRaises(ValueError):
            _finite_borrowed_write_source(two_mutable)
        # Core checks callee interfaces, not global call-graph acyclicity.
        # Do not invoke this target in the VM or via a native adapter.
        for cross_module in (False, True):
            cyclic, _ = recursion_refusal_workspace(cross_module=cross_module)
            self.assertEqual(len(cyclic.as_dict()['functions']), 2)
            self.assertNotIn('exports', cyclic.as_dict())

    def test_new_fixture_preserves_both_bodies_and_marks_only_the_roundtrip_wrapper_new(self):
        from tools.hia_compiler_borrowed_write_workspace import compiler_borrowed_write_workspace
        originals = {fn['name']: fn for fn in self.original.as_dict()['functions']}
        for selected in ('f36', 'f37', 'roundtrip'):
            workspace, provenance = compiler_borrowed_write_workspace(entry=selected)
            actual = {fn['name']: fn for row in workspace['modules']
                      for fn in row['core']['functions']}
            for name in ('f36', 'f37'):
                self.assertIn(name, actual)
                self.assertEqual(actual[name], originals[name])
            self.assertEqual(provenance['compiler_source_sha256'], COMPILER_SHA256)
            self.assertFalse(provenance['executed'])
            self.assertFalse(provenance['f121_or_general_CFG_closed'])
            for row in workspace['modules']:
                self.assertNotIn('exports', row['core'])
            extra = set(actual) - set(originals)
            self.assertEqual(extra, {'roundtrip'})
            self.assertEqual(provenance['new_HIA_function_bodies'], ['roundtrip'])
            if selected == 'roundtrip':
                wrapper = actual[next(iter(extra))]
                calls = [op for block in wrapper['blocks'] for op in block['ops']
                         if op['op'] == 'call']
                self.assertEqual(len(calls), 2)
                aliases = {item['alias']: item['symbol'] for row in workspace['modules']
                           for item in row['imports']}
                self.assertEqual([aliases[op['attrs']['function']] for op in calls],
                                 ['f36', 'f37'])


class MutableBorrowedNativeTests(unittest.TestCase):
    """Four opt-in native controls; each produced entry keeps the original 2s owner."""
    @classmethod
    def setUpClass(cls):
        from tools.build_hia_json_preflight import build, admit_cold_build
        from hepta.hia_scalar_module_object_native import ModuleImageSelection
        from hepta.hia_borrowed_write_native import BorrowedWriteImageSelection

        cold_name = os.environ.get('HEPTA_HIA_BORROWED_WRITE_COLD_REPORT')
        evidence_name = os.environ.get('HEPTA_HIA_BORROWED_WRITE_FIXTURE_EVIDENCE')
        if not cold_name or not evidence_name:
            raise RuntimeError('matching complete-source cold and fresh writable-v2 evidence required')
        cls.folder = Path(evidence_name).absolute()
        if (cls.folder.exists() or cls.folder.is_symlink()
                or cls.folder.parent.resolve() != cls.folder.parent):
            raise RuntimeError('fresh ordinary mutable borrowed fixture directory required')
        cls.folder.mkdir(mode=0o700)
        cls.cold = Path(cold_name).absolute()
        cls.cold_raw = cls.cold.read_bytes()
        outer = json.loads(cls.cold_raw)
        nested = json.loads(Path(outer['nested_report']).read_bytes())
        cls.compiler = Path(nested['generations'][-1]['produced_image'])
        cls.source_map = admit_cold_build(cls.compiler.read_bytes(), cls.cold_raw)
        cls.options, cls.selected, cls.manifests = {}, {}, {}
        roles = {'object': 'borrowed-write-object',
                 'frontend': 'borrowed-write-module-frontend', 'linker': 'borrowed-write-linker'}
        for role, candidate in (
                ('graph', 'core-module-graph'),
                ('object', 'borrowed-write-module-object'),
                ('frontend', 'borrowed-write-module-frontend'),
                ('linker', 'borrowed-write-module-linker')):
            # build() retains the existing 20-second compiler child.
            manifest = build(cls.folder / ('build-' + role), cls.compiler, cls.cold,
                             candidate=candidate)
            digest = sha256(manifest.read_bytes()).hexdigest()
            cls.manifests[role] = (manifest.as_posix(), digest)
            cls.options[role + '_manifest'] = manifest.as_posix()
            cls.options[role + '_manifest_sha256'] = digest
            cls.selected[role] = (ModuleImageSelection('graph', manifest.as_posix(), digest)
                if role == 'graph' else BorrowedWriteImageSelection(roles[role], manifest.as_posix(), digest))
        identities = {role: dict(selected.identity) for role, selected in cls.selected.items()}
        if len({identity['compiler_sha256'] for identity in identities.values()}) != 1:
            raise AssertionError('one exact matching compiler is required for all four native owners')
        for selected in cls.selected.values():
            if not isinstance(selected.native._entry, ctypes._CFuncPtr):
                raise AssertionError('actual mapped native producer entry required')
        for path in ADAPTER_SOURCE_PATHS:
            if sha256((ROOT / path).read_bytes()).hexdigest() != cls.source_map[path]:
                raise AssertionError('owned adapter source outside the admitted source authority')
        cls.write_json(cls.folder / 'selection.json', {
            'schema': 'hepta.audit.borrowed-write-native-selection.v2',
            'cold_report_sha256': sha256(cls.cold_raw).hexdigest(),
            'compiler_sha256': sha256(cls.compiler.read_bytes()).hexdigest(),
            'four_actual_native_owners': identities, 'source_manifest': cls.source_map,
            'source_scope': 'matching-complete-source-cold',
            'memory_authority_intent': MEMORY_AUTHORITY,
            'storage_authority_granted_by_manifest': False,
            'f121_or_general_CFG_closed': False,
        })

    @classmethod
    def tearDownClass(cls):
        from tools.build_hia_json_preflight import current_sources
        if cls.cold.read_bytes() != cls.cold_raw or current_sources() != cls.source_map:
            raise AssertionError('cold or complete source authority changed')
        for selected in cls.selected.values():
            selected.check()

    @staticmethod
    def write_json(path, value):
        raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()
        # All test labels are single-use; never overwrite prior evidence.
        with path.open('xb') as stream:
            stream.write(raw)
        return sha256(raw).hexdigest()

    @staticmethod
    def exclusive_bytes(path, value):
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC | os.O_NOFOLLOW, 0o600)
        try:
            offset = 0
            while offset < len(value):
                count = os.write(fd, value[offset:])
                if count <= 0:
                    raise AssertionError('short immutable fixture write')
                offset += count
        finally:
            os.close(fd)

    @staticmethod
    def read_owned_file(path, maximum, *, exact_mode=None):
        """The parent reads only after owner cleanup, using the actual named inode."""
        if path.resolve(strict=True) != path:
            raise AssertionError('owned file path changed')
        fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
        def signature(st):
            return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid,
                    st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
        try:
            before = os.fstat(fd)
            if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                    or before.st_uid != os.geteuid() or before.st_mode & 0o022
                    or not 0 <= before.st_size <= maximum
                    or exact_mode is not None and stat.S_IMODE(before.st_mode) != exact_mode):
                raise AssertionError('owned file custody differs')
            chunks, length = [], 0
            while True:
                chunk = os.read(fd, min(65536, maximum + 1 - length))
                if not chunk:
                    break
                chunks.append(chunk)
                length += len(chunk)
                if length > maximum:
                    raise AssertionError('bounded parent read exceeded')
            raw = b''.join(chunks)
            after = os.fstat(fd)
            if (signature(before) != signature(after)
                    or signature(os.stat(path, follow_symlinks=False)) != signature(after)
                    or len(raw) != after.st_size):
                raise AssertionError('owned bytes changed while the parent observed them')
            identity = {'dev': after.st_dev, 'ino': after.st_ino, 'mode': after.st_mode,
                        'uid': after.st_uid, 'gid': after.st_gid, 'nlink': after.st_nlink,
                        'size': after.st_size}
            return raw, identity
        finally:
            os.close(fd)

    def observed_entries(self):
        from hepta.hia_core_module_graph_native import NativeCoreModuleGraph
        from hepta.hia_scalar_module_object_native import ModuleImageSelection
        from hepta.hia_borrowed_write_native import (
            BorrowedWriteImageSelection, NativeBorrowedWriteModuleObject,
            NativeBorrowedWriteModuleFrontend, NativeBorrowedWriteModuleLinker)
        counts = {'graph': 0, 'module_frontend': 0, 'module_object': 0, 'borrowed_linker': 0}
        roles = {
            'graph': ('graph', NativeCoreModuleGraph),
            'borrowed-write-object': ('module_object', NativeBorrowedWriteModuleObject),
            'borrowed-write-module-frontend': ('module_frontend', NativeBorrowedWriteModuleFrontend),
            'borrowed-write-linker': ('borrowed_linker', NativeBorrowedWriteModuleLinker),
        }
        stack = ExitStack()
        def observer(original):
            def initialize(instance, role, *args, **kwargs):
                original(instance, role, *args, **kwargs)
                key, factory = roles[role]
                entry = instance.native._entry
                if type(instance.native) is not factory or not isinstance(entry, ctypes._CFuncPtr):
                    raise AssertionError('actual native owner entry required')
                def counted(*values):
                    counts[key] += 1
                    return entry(*values)
                stack.callback(setattr, instance.native, '_entry', entry)
                instance.native._entry = counted
            return initialize
        stack.enter_context(patch.object(ModuleImageSelection, '__init__',
                                         observer(ModuleImageSelection.__init__)))
        stack.enter_context(patch.object(BorrowedWriteImageSelection, '__init__',
                                         observer(BorrowedWriteImageSelection.__init__)))
        return stack, counts

    def build_case(self, label, workspace, entry):
        from hepta.hia_borrowed_write_modules import build_borrowed_write_workspace
        from hepta.hia_borrowed_write_native import BUILD_PROFILE, packet_assembly
        folder = self.folder / label
        stack, counts = self.observed_entries()
        with stack, patch('hepta.hia_scalar_modules._module_packet',
                          side_effect=AssertionError('host packet fallback reached')), \
                patch('hepta.hia_scalar_modules._render_assembly_document',
                      side_effect=AssertionError('host assembly fallback reached')):
            image = build_borrowed_write_workspace(workspace, folder, entry=entry,
                        memory_authority=MEMORY_AUTHORITY, **self.options)
        record = json.loads((folder / 'build.json').read_bytes())
        wanted = {'graph': 1, 'module_frontend': len(workspace['modules']),
                  'module_object': len(workspace['modules']), 'borrowed_linker': 1}
        self.assertEqual(counts, wanted)
        self.assertEqual(record['native_entries'], wanted)
        self.assertEqual(record['schema'], 'hepta.hia.borrowed-write-module-build.v2')
        self.assertEqual(record['status'], 'NATIVE_BORROWED_WRITE_MODULES_LINKED_UNEXECUTED')
        self.assertEqual(record['profile'], BUILD_PROFILE)
        self.assertEqual(record['module_object_profile'], PROFILE)
        self.assertEqual(record['source_manifest'], self.source_map)
        self.assertEqual(record['memory_authority_requested'], MEMORY_AUTHORITY)
        self.assertEqual(record['entry_abi']['memory_authority_required'], MEMORY_AUTHORITY)
        self.assertEqual(record['entry_abi']['logical_slot_bytes'], 16)
        self.assertEqual(record['entry_abi']['write_semantics'],
                         'ordered-byte-stores-with-visible-prefix-on-trap')
        self.assertEqual(record['native_graph_receipt']['core_scalar_exports'], [])
        self.assertIn(entry, record['logical_entry_export_names'])
        for name in ('host_assembly_or_packet_rendering', 'host_instruction_or_relocation_emission',
                     'frontend_grants_semantic_admission', 'borrowed_pointer_ownership_established',
                     'memory_authority_established_by_build', 'os_entry_is_borrowed_C_ABI',
                     'target_executed', 'all_input_refinement_proved', 'general_resource_or_CFG_ABI',
                     'ordinary_SysV_ELF_object_compatibility', 'default_MCP_or_compiler_activated'):
            self.assertIs(record[name], False, name)
        self.assertEqual(sha256(image.read_bytes()).hexdigest(), record['executable_sha256'])
        checked = verify_program(json.loads((folder / 'linked-core.json').read_bytes()))
        self.assertEqual(checked.sha256, record['core_sha256'])
        self.assertNotIn('exports', checked.as_dict())
        fn = next(fn for fn in checked.as_dict()['functions'] if fn['name'] == entry)
        self.assertEqual(record['entry_abi']['parameters'], [p['type'] for p in fn['params']])
        self.assertEqual(record['entry_abi']['returns'], ['u64'])
        self.assertEqual(set(record['entry_abi']['effects']), {'read', 'write', 'trap'})
        for index, row in enumerate(record['modules']):
            request = (folder / ('module-' + str(index) + '.packet.json')).read_bytes()
            packet = (folder / ('module-' + str(index) + '.packet.bin')).read_bytes()
            body = (folder / ('module-' + str(index) + '.hepta')).read_bytes()
            object_raw = (folder / ('module-' + str(index) + '.o')).read_bytes()
            self.assertEqual(packet_assembly(packet), body)
            self.assertEqual(sha256(request).hexdigest(), row['native_module_frontend_input']['sha256'])
            self.assertEqual(sha256(packet).hexdigest(), row['packet_sha256'])
            self.assertEqual(sha256(object_raw).hexdigest(), row['object_sha256'])
        self.write_json(folder / 'actual-native-entries.json', counts)
        return folder, record

    def prepare_request(self, folder, label, buffer, scalars, expectation):
        buffer_name = 'owned-buffer-' + label + '.bin'
        storage_name = 'owned-write-' + label + '.bin'
        self.assertFalse(os.path.lexists(folder / storage_name))
        self.assertFalse(os.path.lexists(folder / (storage_name + '.before.json')))
        self.exclusive_bytes(folder / buffer_name, buffer)
        return {
            'schema': 'hepta.audit.owned-borrowed-write-fixture-request.v2',
            'source_root': ROOT.as_posix(),
            'source_sha256': {path: self.source_map[path] for path in ADAPTER_SOURCE_PATHS},
            'build_root': folder.as_posix(),
            'build_sha256': sha256((folder / 'build.json').read_bytes()).hexdigest(),
            'buffer_name': buffer_name, 'buffer_sha256': sha256(buffer).hexdigest(),
            'scalars_u64': scalars, 'expectation': expectation,
            'memory_authority': MEMORY_AUTHORITY, 'storage_name': storage_name,
        }

    def run_child(self, folder, label, request):
        from tools.hia_selfhost_process_owner import run_owned
        request_path = folder / ('owned-request-' + label + '.json')
        request_sha = self.write_json(request_path, request)
        stdout = folder / ('owned-' + label + '.stdout.raw')
        stderr = folder / ('owned-' + label + '.stderr.raw')
        command = [sys.executable, '-I', '-B', OWNED_ADAPTER.as_posix(),
                   request_path.as_posix(), request_sha]
        owned = run_owned(command, cwd=folder,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
            stdout_path=stdout, stderr_path=stderr,
            receipt_path=folder / ('owned-' + label + '.owner.json'),
            qualification_seconds=2)
        self.assertTrue(owned['exit_observed_before_deadline'])
        self.assertFalse(owned['timed_out'])
        self.assertTrue(owned['cleanup']['complete'])
        self.assertTrue(owned['cleanup']['observed_echild'])
        return owned, stdout, stderr, request_sha


    def owned_observe(self, folder, label, buffer, scalars, *, trap=None, expected=None,
                      expected_after=None):
        record = json.loads((folder / 'build.json').read_bytes())
        checked = verify_program(json.loads((folder / 'linked-core.json').read_bytes()))
        reference = reference_call(checked, record['entry'], buffer, scalars)
        self.assertEqual(reference['trap'], trap)
        if trap is None:
            self.assertEqual(reference['values'], [expected])
            expectation = {'mode': 'value', 'u64': expected}
        else:
            self.assertIn(trap, ('bounds', 'overflow'))
            self.assertIsNone(reference['values'])
            expectation = {'mode': 'SIGILL'}
        self.assertIsInstance(expected_after, bytes)
        self.assertEqual(reference['after'], expected_after)
        request = self.prepare_request(folder, label, buffer, scalars, expectation)
        self.write_json(folder / ('reference-' + label + '.json'), {
            'schema': 'hepta.audit.independent-word-reference.v2',
            'core_sha256': checked.sha256, 'entry': record['entry'],
            'buffer_sha256': sha256(buffer).hexdigest(), 'scalars_u64': scalars,
            'independent_Core_expected': expectation, 'trap_code': trap,
            'expected_after_sha256': sha256(expected_after).hexdigest(),
            'expected_after_hex': expected_after.hex(), 'reference_steps': reference['steps'],
            'atomic_write_claimed': False,
        })
        owned, stdout, stderr, request_sha = self.run_child(folder, label, request)
        self.assertEqual(owned['status'], 'QUALIFICATION_FAILED' if trap else 'OWNED_PROCESS_COMPLETED')
        self.assertEqual(owned['supervisor_returncode'], 1 if trap else 0)
        self.assertEqual(owned['returncode'], -signal.SIGILL if trap else 0)
        # Parent observation starts after the original owner reports ECHILD.
        storage_path = folder / request['storage_name']
        guarded, identity = self.read_owned_file(storage_path, (1 << 20) + 32, exact_mode=0o600)
        before_raw, _ = self.read_owned_file(folder / (request['storage_name'] + '.before.json'), 65536)
        before = json.loads(before_raw)
        self.assertEqual(before['schema'], 'hepta.audit.owned-mutable-region-created.v1')
        self.assertEqual(before['identity'], identity)
        self.assertEqual(before['memory_authority'], MEMORY_AUTHORITY)
        self.assertEqual(before['storage_name'], request['storage_name'])
        self.assertEqual(before['guarded_bytes'], len(buffer) + 32)
        self.assertEqual(before['guarded_sha256'], sha256(CANARY_BEFORE + buffer + CANARY_AFTER).hexdigest())
        self.assertEqual(before['payload_bytes'], len(buffer))
        self.assertEqual(before['single_mutable_argument_slot'], 0)
        self.assertIs(before['new_exclusive_file'], True)
        self.assertIs(before['parent_observation_after_owned_cleanup_only'], True)
        self.assertEqual(len(guarded), len(buffer) + 32)
        self.assertEqual(guarded[:16], CANARY_BEFORE)
        self.assertEqual(guarded[-16:], CANARY_AFTER)
        self.assertEqual(guarded[16:-16], expected_after)
        immutable, _ = self.read_owned_file(folder / request['buffer_name'], 1 << 20, exact_mode=0o600)
        self.assertEqual(immutable, buffer)
        parent = {
            'schema': 'hepta.audit.parent-owned-write-observation.v2',
            'request_sha256': request_sha, 'owned_returncode': owned['returncode'],
            'exit_observed_before_deadline': owned['exit_observed_before_deadline'],
            'cleanup_observed_echild': owned['cleanup']['observed_echild'],
            'storage_identity': identity, 'guarded_after_sha256': sha256(guarded).hexdigest(),
            'payload_after_sha256': sha256(guarded[16:-16]).hexdigest(),
            'expected_after_sha256': sha256(expected_after).hexdigest(),
            'parent_read_only_after_cleanup': True, 'canaries_equal': True,
            'prefix_observed_on_SIGILL': trap is not None,
            'source_initial_buffer_unchanged': True,
        }
        self.write_json(folder / ('parent-observation-' + label + '.json'), parent)
        if trap is None:
            self.assertEqual(stderr.read_bytes(), b'')
            observed = json.loads(stdout.read_bytes())
            self.assertEqual(observed['schema'], 'hepta.audit.owned-borrowed-write-full-u64.v2')
            self.assertEqual(observed['actual_result_u64'], expected)
            self.assertEqual(observed['status_u32'], 0)
            self.assertEqual(observed['native_calls'], 1)
            self.assertEqual(observed['request_sha256'], request_sha)
            self.assertEqual(observed['entry_abi'], record['entry_abi'])
            self.assertEqual(observed['source_sha256'], request['source_sha256'])
            self.assertEqual(observed['memory_authority'], MEMORY_AUTHORITY)
            self.assertEqual(observed['storage_name'], request['storage_name'])
            self.assertEqual(observed['guarded_after_sha256'], parent['guarded_after_sha256'])
            self.assertEqual(observed['payload_after_sha256'], parent['payload_after_sha256'])
            self.assertEqual(observed['single_mutable_argument_slot'], 0)
            for name in ('new_exclusive_file', 'buffer_canaries_equal', 'result_canaries_equal',
                         'mapping_before_after_identical', 'retained_files_before_after_equal'):
                self.assertIs(observed[name], True, name)
            self.assertIs(observed['partial_store_is_atomic'], False)
            self.assertIs(observed['os_entry_called'], False)
        else:
            self.assertEqual(stdout.read_bytes(), b'')
        return parent

    def test_real_roundtrip_full_u64_and_both_original_functions(self):
        from tools.hia_compiler_borrowed_write_workspace import compiler_borrowed_write_workspace
        workspace, provenance = compiler_borrowed_write_workspace(entry='roundtrip')
        folder, record = self.build_case('roundtrip', workspace, 'roundtrip')
        self.write_json(folder / 'real-compiler-provenance.json', provenance)
        self.assertEqual(len(record['modules']), 3)
        self.assertEqual(record['entry_abi']['parameters'], ['mutbuf', 'u64', 'u64'])
        for index, value in enumerate(FULL_WORD_VALUES):
            offset = (0, 1, 7)[index % 3]
            initial = b'\x5d' * (offset + 11)
            trap, after = word_store_oracle(initial, offset, value)
            self.assertIsNone(trap)
            self.owned_observe(folder, 'full-' + str(index), initial, [offset, value],
                               expected=value, expected_after=after)
        workspace, _ = compiler_borrowed_write_workspace(entry='f36')
        writer, _ = self.build_case('direct-writer', workspace, 'f36')
        initial, value = b'\x6b' * 10, 0xfedcba9876543210
        _, after = word_store_oracle(initial, 1, value)
        self.owned_observe(writer, 'direct', initial, [1, value], expected=0, expected_after=after)
        workspace, _ = compiler_borrowed_write_workspace(entry='f37')
        reader, _ = self.build_case('direct-reader', workspace, 'f37')
        self.owned_observe(reader, 'direct', after, [1], expected=value, expected_after=after)

    def test_each_short_prefix_and_first_fault_are_observed_after_SIGILL_cleanup(self):
        from tools.hia_compiler_borrowed_write_workspace import compiler_borrowed_write_workspace
        workspace, _ = compiler_borrowed_write_workspace(entry='f36')
        folder, _ = self.build_case('prefixes', workspace, 'f36')
        value = 0xfedcba9876543210
        for prefix in range(8):
            initial = b'\x59' * prefix
            trap, after = word_store_oracle(initial, 0, value)
            self.assertEqual(after, value.to_bytes(8, 'little')[:prefix])
            self.owned_observe(folder, 'prefix-' + str(prefix), initial, [0, value],
                               trap=trap, expected_after=after)
        for index, offset in enumerate((1, 7, 8, 1 << 63, MASK - 7, MASK - 1, MASK)):
            initial = b'\xc9' * 8
            trap, after = word_store_oracle(initial, offset, value)
            self.assertEqual(trap, 'bounds')
            if offset >= 8:
                self.assertEqual(after, initial)
            self.owned_observe(folder, 'offset-' + str(index), initial, [offset, value],
                               trap=trap, expected_after=after)

    def test_u8_wrap_unsigned_shift63_and_shift64_trap_preserve_order(self):
        checked = cast_and_shift_core()
        workspace = single_module_workspace(checked, 'mutable_cast_and_shift', 'store_then_shift')
        folder, _ = self.build_case('cast-shift', workspace, 'store_then_shift')
        cases = ((MASK, 0, MASK), (MASK, 63, 1), (1 << 63, 63, 1),
                 (MASK >> 1, 63, 0), (0x123456789abcdef0, 8, 0x00123456789abcde))
        for index, (value, amount, result) in enumerate(cases):
            self.owned_observe(folder, 'shift-' + str(index), b'\x3d\x84', [value, amount],
                               expected=result, expected_after=bytes([value & 0xff, 0x84]))
        for index, amount in enumerate((64, 65, MASK)):
            self.owned_observe(folder, 'shift-trap-' + str(index), b'\x3d\x84', [MASK, amount],
                               trap='overflow', expected_after=b'\xff\x84')
        self.owned_observe(folder, 'first-bounds', b'', [MASK, 64],
                           trap='bounds', expected_after=b'')

    def test_authority_alias_and_old_v1_cannot_grant_an_entry_or_owned_storage(self):
        from tools.hia_compiler_borrowed_write_workspace import compiler_borrowed_write_workspace
        from hepta.hia_borrowed_module_native import BorrowedImageSelection
        from hepta.hia_borrowed_write_native import PROFILE as actual_profile
        self.assertEqual(actual_profile, PROFILE)
        manifest_path, digest = self.manifests['object']
        with self.assertRaisesRegex(ValueError, 'invalid borrowed borrowed image manifest'):
            BorrowedImageSelection('borrowed-object', manifest_path, digest)
        workspace, _ = compiler_borrowed_write_workspace(entry='f36')
        folder, _ = self.build_case('authority', workspace, 'f36')
        initial = b'\x61' * 8
        negatives = (
            ('readonly', {'memory_authority': 'borrowed-readonly-mutbuf.v1'}),
            ('unknown', {'memory_authority': 'unknown'}),
            ('missing', {'memory_authority': None}),
            ('pointer', {'pointer': 0}),
            ('alias-slot', {'mutable_alias_slot': 1}),
        )
        for label, change in negatives:
            request = self.prepare_request(folder, label, initial, [0, MASK], {'mode': 'value', 'u64': 0})
            request.update(change)
            owned, stdout, stderr, _ = self.run_child(folder, label, request)
            self.assertEqual((owned['status'], owned['supervisor_returncode'], owned['returncode']),
                             ('QUALIFICATION_FAILED', 1, 1))
            self.assertEqual(stdout.read_bytes(), b'')
            self.assertTrue(stderr.read_bytes())
            self.assertFalse(os.path.lexists(folder / request['storage_name']))
            self.assertFalse(os.path.lexists(folder / (request['storage_name'] + '.before.json')))
            self.assertEqual((folder / request['buffer_name']).read_bytes(), initial)
        # An authority string and an already-existing private file are insufficient.
        label = 'preexisting'
        request = self.prepare_request(folder, label, initial, [0, MASK], {'mode': 'value', 'u64': 0})
        existing = CANARY_BEFORE + b'\x42' * 8 + CANARY_AFTER
        self.exclusive_bytes(folder / request['storage_name'], existing)
        before, identity = self.read_owned_file(folder / request['storage_name'], 64, exact_mode=0o600)
        owned, stdout, stderr, _ = self.run_child(folder, label, request)
        self.assertEqual((owned['status'], owned['supervisor_returncode'], owned['returncode']),
                         ('QUALIFICATION_FAILED', 1, 1))
        self.assertEqual(stdout.read_bytes(), b'')
        self.assertTrue(stderr.read_bytes())
        after, after_identity = self.read_owned_file(folder / request['storage_name'], 64, exact_mode=0o600)
        self.assertEqual((after, after_identity), (before, identity))
        self.assertFalse(os.path.lexists(folder / (request['storage_name'] + '.before.json')))
        self.assertEqual((folder / request['buffer_name']).read_bytes(), initial)
        # Module-level dependency cycles and local mutual calls stop in distinct
        # native build owners. No cyclic target is linked or invoked here.
        from hepta.hia_borrowed_write_modules import build_borrowed_write_workspace
        for cross_module in (False, True):
            checked, cyclic = recursion_refusal_workspace(cross_module=cross_module)
            self.assertEqual(len(checked.as_dict()['functions']), 2)
            destination = self.folder / ('refuse-cross-cycle' if cross_module else 'refuse-local-cycle')
            stack, counts = self.observed_entries()
            message = ('module dependency cycle' if cross_module
                       else 'outside first-mutbuf/u64 single-block module profile')
            with stack, self.assertRaisesRegex(ValueError, message) as rejected:
                build_borrowed_write_workspace(cyclic, destination, entry='cycle_a',
                    memory_authority=MEMORY_AUTHORITY, **self.options)
            wanted = {'graph': 1, 'module_frontend': 0 if cross_module else 1,
                      'module_object': 0 if cross_module else 1, 'borrowed_linker': 0}
            self.assertEqual(counts, wanted)
            self.assertFalse(destination.exists())
            self.write_json(self.folder / ('cross-cycle-refusal.json' if cross_module
                                           else 'local-cycle-refusal.json'), {
                'schema': 'hepta.audit.borrowed-write-cycle-build-refusal.v2',
                'Core_type_admitted': True, 'Core_proves_call_graph_acyclic': False,
                'refusal_layer': 'module_graph' if cross_module else 'object_check_calls',
                'native_entries': counts, 'error': str(rejected.exception),
                'linked_target_created': False, 'cyclic_target_executed': False,
                'two_second_owner_used_as_recursion_proof': False,
            })


if __name__ == '__main__':
    unittest.main()
