"""Exact compiler f35/f38/f39 and opt-in finite borrowed CFG v3 controls.

Core admission, native graph/object admission and owned target observations are
separate gates. No cyclic target is executed. Every produced entry uses the
existing two-second process owner; shared-byte observation begins after cleanup.
The old single-block writable profile and its tests remain unchanged.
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
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_module_graph_native import WORKSPACE_SCHEMA
from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_program_runtime import HIAProgramTrap, _Machine, _Owner, _View

ROOT = Path(__file__).resolve().parents[1]
MASK = (1 << 64) - 1
MEMORY_AUTHORITY = 'owned-exclusive-mutbuf.v1'
PROFILE = 'hia.borrowed-cfg-u64-slots.v3-linux-x86_64'
CFG_PROFILE = 'one-to-three-topologically-ordered-blocks.v1'
# Same historical whole compiler and spans; current compiler generation is independent.
COMPILER_PATH = 'tests/fixtures/hia_selfhost_afe63724.hepta'
COMPILER_BYTES = 466227
COMPILER_SHA256 = 'afe63724c1df9cd8aeccdac8909c345ce2fd589815a8aea563cec45e96773b76'
ORIGINAL_FUNCTION_SHA256 = {
    'f35': 'd5babe4d820731b017f5479c0c0a7fb52fcac03c8de83d1d02f5cec8bc13ee6e',
    'f38': '9f486c8c25dbc0ca42a0c319aead36e5d257949b792adfcf6d59cc512a63cb6f',
    'f39': '1efb217133ad6e76722809d839ffbf3983265de11d4c0261410ab48876f59237',
}
OWNED_ADAPTER = ROOT / 'tests/hia_borrowed_cfg_owned_adapter.py'
ADAPTER_SOURCE_PATHS = (
    'hepta/hia_json_preflight_native.py',
    'hepta/hia_borrowed_modules.py',
    'hepta/hia_borrowed_cfg_native.py',
    'hepta/hia_borrowed_cfg_modules.py',
    'tests/hia_borrowed_cfg_owned_adapter.py',
)
CANARY_BEFORE, CANARY_AFTER = b'\xa7' * 16, b'\x7a' * 16
WORD_VALUES = (
    0, 1, 0xff, 0x100, 0x7fffffff, 0x80000000, 0xffffffff,
    0x100000000, 0x8000000000000000, 0x0123456789abcdef, MASK,
)
SOURCE_WORD_VALUES = tuple(dict.fromkeys((*WORD_VALUES, *(1 << bit for bit in range(64)))))


def original_cfg_core():
    raw = (ROOT / COMPILER_PATH).read_bytes()
    if len(raw) != COMPILER_BYTES or sha256(raw).hexdigest() != COMPILER_SHA256:
        raise AssertionError('the exact original compiler source changed')
    spans = {}
    for name, digest in ORIGINAL_FUNCTION_SHA256.items():
        matches = list(re.finditer(rb'(?ms)^fn ' + name.encode() + rb'\([^\n]*\n.*?^end\n', raw))
        if len(matches) != 1 or sha256(matches[0].group()).hexdigest() != digest:
            raise AssertionError('the original compiler function span changed: ' + name)
        spans[name] = matches[0].group()
    return assemble_program(
        b'hia-asm.v1 hepta.hia.program.v8 original_cfg_word_semantics\n'
        + b''.join(spans.values())), spans


def word32_oracle(buffer, offset, value=None):
    """Independent low-to-high four-byte oracle, with u64 address addition."""
    if type(buffer) is not bytes or type(offset) is not int or not 0 <= offset <= MASK:
        raise ValueError('immutable bytes and full u64 offset required')
    if value is not None and (type(value) is not int or not 0 <= value <= MASK):
        raise ValueError('full u64 input required')
    after, result = bytearray(buffer), 0
    for index in range(4):
        address = (offset + index) & MASK
        if address >= len(after):
            return 'bounds', None, bytes(after)
        if value is None:
            result |= after[address] << (index * 8)
        else:
            after[address] = (value >> (index * 8)) & 0xff
    return None, result if value is None else 0, bytes(after)


def f35_oracle(buffer, value):
    """The original branch order, without calling the VM or generated code."""
    trap, occupied, after = word32_oracle(buffer, 40)
    if trap or occupied != 0:
        return trap, None if trap else 0, after
    trap, _, after = word32_oracle(after, 40, value)
    if trap:
        return trap, None, after
    trap, copied, after = word32_oracle(after, 24)
    if trap:
        return trap, None, after
    return word32_oracle(after, 104, copied)


def cfg_buffer(size, *, occupied=0, word24=0x89abcdef):
    raw = bytearray((index * 29 + 0x53) & 0xff for index in range(size))
    for at, value in ((24, word24), (40, occupied)):
        if at + 4 <= size:
            raw[at:at + 4] = value.to_bytes(4, 'little')
    return bytes(raw)


def parallel_edge_core():
    # Different successor arities are legal. Both mutbuf words and all scalar
    # words must survive the parallel transfer, repeated arguments and reorder.
    return assemble_program(
        b'hia-asm.v1 hepta.hia.program.v8 cfg_parallel_edge\n'
        b'fn edge_mix(buf:mutbuf,flag:u64,x:u64,y:u64) -> (u64) effects(trap,write,read) entry(b0)\n'
        b'block b0(buf:mutbuf,flag:u64,x:u64,y:u64)\n'
        b'  zero:u64 = const() {"value":0}\n'
        b'  choice:bool = compare.eq(flag,zero)\n'
        b'  branch choice b1(buf,y,x) b2(buf,x,y,y)\n'
        b'block b1(midbuf:mutbuf,midleft:u64,midright:u64)\n'
        b'  origin:u64 = const() {"value":0}\n'
        b'  origin_index:usize = int.cast(origin) {"mode":"wrap"}\n'
        b'  first:u8 = int.cast(midleft) {"mode":"wrap"}\n'
        b'  _ = buffer.store(midbuf,origin_index,first)\n'
        b'  jump b2(midbuf,midright,midleft,midright)\n'
        b'block b2(endbuf:mutbuf,a:u64,b:u64,c:u64)\n'
        b'  index:usize = int.cast(a) {"mode":"wrap"}\n'
        b'  low:u8 = int.cast(b) {"mode":"wrap"}\n'
        b'  _ = buffer.store(endbuf,index,low)\n'
        b'  result:u64 = bit.xor(b,c)\n'
        b'  ret(result)\n'
        b'end\n')


def parallel_edge_oracle(buffer, flag, x, y):
    if type(buffer) is not bytes or any(type(v) is not int or not 0 <= v <= MASK
                                        for v in (flag, x, y)):
        raise ValueError('exact bytes and three u64 scalars required')
    after = bytearray(buffer)
    if flag == 0:
        if not after:
            return 'bounds', None, bytes(after)
        after[0] = y & 0xff
    if x >= len(after):
        return 'bounds', None, bytes(after)
    after[x] = y & 0xff
    return None, y ^ (x if flag == 0 else y), bytes(after)


def _fn(name, params, blocks):
    return {'name': name, 'params': copy.deepcopy(params), 'returns': ['u64'],
            'effects': ['read', 'write', 'trap'], 'entry': 'b0', 'blocks': blocks}


def _params(*pairs):
    return [{'name': name, 'type': kind} for name, kind in pairs]


def _block(name, params, term, ops=()):
    return {'id': name, 'params': copy.deepcopy(params), 'ops': list(ops),
            'term': copy.deepcopy(term)}


def _const(name, value=0):
    return {'op': 'const', 'args': [], 'out': [{'name': name, 'type': 'u64'}],
            'attrs': {'value': value}}


def cfg_refusal_documents():
    """Separate legal-but-outside-profile Core from raw invalid representation.

    Unreachable blocks and edges to the entry are rejected by whole Core.
    Self edges below target a non-entry header: Core types it, while this v3
    profile rejects it. None of these cyclic targets is ever executed.
    """
    ep = _params(('buf', 'mutbuf'), ('x', 'u64'))
    bp = _params(('nextbuf', 'mutbuf'), ('nextx', 'u64'))
    cp = _params(('lastbuf', 'mutbuf'), ('lastx', 'u64'))
    doc = lambda blocks, params=ep: {
        'schema': 'hepta.hia.program.v8', 'module': 'raw_cfg_refusal',
        'functions': [_fn('target', params, blocks)]}
    ret = lambda value: {'op': 'ret', 'values': [value]}
    jump = lambda name, *args: {'op': 'jump', 'target': name, 'args': list(args)}
    cases = []
    cases.append(('backward-declaration', True, doc([
        _block('b0', ep, jump('b2', 'buf', 'x')),
        _block('b1', bp, ret('nextx')),
        _block('b2', cp, jump('b1', 'lastbuf', 'lastx')),
    ])))
    cases.append(('nonentry-self-edge', True, doc([
        _block('b0', ep, jump('b1', 'buf', 'x')),
        _block('b1', bp, jump('b1', 'nextbuf', 'nextx')),
    ])))
    dp = _params(('finalbuf', 'mutbuf'), ('finalx', 'u64'))
    cases.append(('four-blocks', True, doc([
        _block('b0', ep, jump('b1', 'buf', 'x')),
        _block('b1', bp, jump('b2', 'nextbuf', 'nextx')),
        _block('b2', cp, jump('b3', 'lastbuf', 'lastx')),
        _block('b3', dp, ret('finalx')),
    ])))
    cases.append(('unreachable', False, doc([
        _block('b0', ep, ret('x')), _block('b1', bp, ret('nextx')),
    ])))
    cases.append(('entry-edge', False, doc([
        _block('b0', ep, jump('b0', 'buf', 'x')),
    ])))
    # No reference to a missing parameter: this isolates the native entry
    # arity guard instead of an unrelated undefined value.
    cases.append(('entry-fewer', False, doc([
        _block('b0', _params(('buf', 'mutbuf')), ret('answer'), [_const('answer')]),
    ])))
    cases.append(('entry-more', False, doc([
        _block('b0', ep + _params(('extra', 'u64')), ret('x')),
    ])))
    double = _params(('buf', 'mutbuf'), ('other', 'mutbuf'), ('x', 'u64'))
    cases.append(('two-mutable-parameters', True, doc([
        _block('b0', double, ret('x')),
    ], double)))
    ro = _params(('buf', 'readbuf'), ('x', 'u64'))
    cases.append(('readonly-first-parameter', True, doc([
        _block('b0', ro, ret('x')),
    ], ro)))
    wrong = _params(('nextbuf', 'mutbuf'), ('nextx', 'mutbuf'), ('answer', 'u64'))
    cases.append(('duplicated-resource-edge', False, doc([
        _block('b0', ep, jump('b1', 'buf', 'buf', 'x')),
        _block('b1', wrong, ret('answer')),
    ])))
    boolean = _params(('nextbuf', 'mutbuf'), ('choice', 'bool'))
    boolean_op = {'op': 'compare.eq', 'args': ['x', 'x'],
                  'out': [{'name': 'cond', 'type': 'bool'}], 'attrs': {}}
    cases.append(('non-u64-block-parameter', True, doc([
        _block('b0', ep, jump('b1', 'buf', 'cond'), [boolean_op]),
        _block('b1', boolean, ret('answer'), [_const('answer')]),
    ])))
    return cases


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




class BorrowedCfgSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original, cls.spans = original_cfg_core()

    def test_exact_original_three_functions_five_blocks_and_private_core(self):
        document = self.original.as_dict()
        self.assertNotIn('exports', document)
        self.assertEqual([fn['name'] for fn in document['functions']], ['f35', 'f38', 'f39'])
        expected = {'f35': (3, 11, 0, 0), 'f38': (1, 30, 4, 0), 'f39': (1, 27, 0, 4)}
        self.assertEqual(sum(len(fn['blocks']) for fn in document['functions']), 5)
        self.assertEqual(sum(len(block['ops']) for fn in document['functions']
                             for block in fn['blocks']), 68)
        for fn in document['functions']:
            blocks, operations, stores, loads = expected[fn['name']]
            with self.subTest(function=fn['name']):
                self.assertEqual(len(fn['blocks']), blocks)
                ops = [op for block in fn['blocks'] for op in block['ops']]
                self.assertEqual(len(ops), operations)
                self.assertEqual(sum(op['op'] == 'buffer.store' for op in ops), stores)
                self.assertEqual(sum(op['op'] == 'buffer.load' for op in ops), loads)
                self.assertEqual(fn['params'][0]['type'], 'mutbuf')
                self.assertTrue(all(p['type'] == 'u64' for p in fn['params'][1:]))
                self.assertEqual(fn['returns'], ['u64'])
                self.assertEqual(fn['effects'], ['read', 'write', 'trap'])
                self.assertEqual(sha256(self.spans[fn['name']]).hexdigest(),
                                 ORIGINAL_FUNCTION_SHA256[fn['name']])
                for op in ops:
                    if op['op'] == 'buffer.store':
                        self.assertEqual(op['out'], [])
                public = copy.deepcopy(document)
                public['exports'] = [fn['name']]
                with self.assertRaisesRegex(HIAProgramRejected,
                        'public exports cannot carry resource descriptors'):
                    verify_program(public)

    def test_reference_real_f35_selects_only_the_taken_arm_and_keeps_first_fault_prefix(self):
        for occupied in (1, 0x80000000, 0xffffffff):
            initial = cfg_buffer(44, occupied=occupied)
            for value in (0, 1 << 63, MASK):
                with self.subTest(nonzero40=occupied, length=44, value=value):
                    expected = f35_oracle(initial, value)
                    self.assertEqual(expected, (None, 0, initial))
                    observed = reference_call(self.original, 'f35', initial, [value])
                    self.assertEqual((observed['trap'], observed['values'], observed['after']),
                                     (None, [0], initial))
        for size in (0, 24, 39, 40, 41, 42, 43, 44, 104, 105, 106, 107, 108, 112):
            for value in (0, 0xfedcba9876543210, MASK):
                with self.subTest(zero40=True, length=size, value=hex(value)):
                    initial = cfg_buffer(size)
                    trap, result, after = f35_oracle(initial, value)
                    observed = reference_call(self.original, 'f35', initial, [value])
                    self.assertEqual((observed['trap'], observed['values'], observed['after']),
                                     (trap, None if trap else [result], after))
                    if size < 44:
                        self.assertEqual(after, initial)
                    else:
                        self.assertEqual(after[40:44], (value & 0xffffffff).to_bytes(4, 'little'))
                        self.assertEqual(after[24:28], initial[24:28])
                        prefix = max(0, min(4, size - 104))
                        self.assertEqual(after[104:104 + prefix],
                                         initial[24:24 + prefix])
                    self.assertEqual(trap, 'bounds' if size < 108 else None)

    def test_reference_original_four_byte_words_preserve_u64_wrap_and_little_endian(self):
        self.assertEqual((0x89abcdef).to_bytes(4, 'little'), b'\xef\xcd\xab\x89')
        for offset in (0, 1, 7):
            for value in SOURCE_WORD_VALUES:
                with self.subTest(offset=offset, value=hex(value)):
                    initial = b'\x59' * (offset + 7)
                    trap, result, after = word32_oracle(initial, offset, value)
                    self.assertIsNone(trap)
                    wrote = reference_call(self.original, 'f38', initial, [offset, value])
                    self.assertEqual((wrote['trap'], wrote['values'], wrote['after']),
                                     (None, [result], after))
                    self.assertEqual(after[offset:offset + 4],
                                     (value & 0xffffffff).to_bytes(4, 'little'))
                    read = reference_call(self.original, 'f39', after, [offset])
                    self.assertEqual((read['trap'], read['values'], read['after']),
                                     (None, [value & 0xffffffff], after))
        for prefix in range(4):
            initial, value = b'\x59' * prefix, 0xfedcba9876543210
            trap, _, after = word32_oracle(initial, 0, value)
            self.assertEqual((trap, after),
                             ('bounds', value.to_bytes(8, 'little')[:prefix]))
            observed = reference_call(self.original, 'f38', initial, [0, value])
            self.assertEqual((observed['trap'], observed['after']), (trap, after))
        for offset in (4, 5, 8, 1 << 63, MASK - 3, MASK - 1, MASK):
            initial = b'\xc9' * 8
            trap, result, after = word32_oracle(initial, offset, MASK)
            observed = reference_call(self.original, 'f38', initial, [offset, MASK])
            self.assertEqual((observed['trap'], observed['values'], observed['after']),
                             (trap, None if trap else [result], after))
            if offset >= len(initial):
                self.assertEqual(after, initial)
            read = reference_call(self.original, 'f39', initial, [offset])
            read_trap, read_result, _ = word32_oracle(initial, offset)
            self.assertEqual((read['trap'], read['values'], read['after']),
                             (read_trap, None if read_trap else [read_result], initial))

    def test_reference_parallel_scalar_reorder_mutbuf_length_and_branch_first_fault(self):
        checked = parallel_edge_core()
        fn = checked.as_dict()['functions'][0]
        self.assertEqual([len(block['params']) for block in fn['blocks']], [4, 3, 4])
        for flag in (0, 1, 1 << 63, MASK):
            for size, offset in ((3, 2), (2, 2), (1, 0), (0, 0), (3, MASK)):
                for value in (0, 0x8000000000000001, MASK):
                    with self.subTest(flag=flag, size=size, offset=offset, value=hex(value)):
                        initial = b'\x5a' * size
                        trap, result, after = parallel_edge_oracle(initial, flag, offset, value)
                        observed = reference_call(checked, 'edge_mix', initial,
                                                  [flag, offset, value])
                        self.assertEqual((observed['trap'], observed['values'], observed['after']),
                                         (trap, None if trap else [result], after))
                        if size == 2 and offset == 2:
                            self.assertEqual(after, bytes([value & 0xff, 0x5a])
                                             if flag == 0 else initial)

    def test_core_and_native_profile_have_distinct_cfg_resource_and_effect_gates(self):
        from hepta.hia_borrowed_cfg_modules import _finite_borrowed_cfg_source
        from hepta.hia_borrowed_write_modules import _finite_borrowed_write_source
        for checked in (self.original, parallel_edge_core()):
            self.assertEqual(_finite_borrowed_cfg_source(checked), checked.as_dict())
            with self.assertRaises(ValueError):
                _finite_borrowed_write_source(checked)
        cases = cfg_refusal_documents()
        self.assertEqual(len({name for name, _, _ in cases}), len(cases))
        for label, core_admitted, document in cases:
            with self.subTest(case=label):
                if core_admitted:
                    checked = verify_program(document)
                    with self.assertRaises(ValueError):
                        _finite_borrowed_cfg_source(checked)
                else:
                    with self.assertRaises(HIAProgramRejected):
                        verify_program(document)
        reordered = self.original.as_dict()
        reordered['functions'][0]['effects'] = ['trap', 'write', 'read']
        _finite_borrowed_cfg_source(verify_program(reordered))
        for effects in (['read', 'write', 'trap', 'read'],
                        ['read', 'write', 'unknown_effect']):
            changed = self.original.as_dict()
            changed['functions'][0]['effects'] = effects
            with self.subTest(effects=effects), self.assertRaises(HIAProgramRejected):
                verify_program(changed)
        owner = _Owner(-1, bytearray(b'\x59' * 4))
        machine = _Machine(self.original, 2000000, 16 << 20, None, 256)
        with self.assertRaisesRegex(HIAProgramRejected, 'write through non-mutable view'):
            machine.invoke(machine.functions['f38'], [_View(owner, False), 0, MASK])
        self.assertEqual(bytes(owner.data), b'\x59' * 4)
        # Well-typed mutual calls are not a whole-Core termination proof.
        for cross_module in (False, True):
            typed, _ = recursion_refusal_workspace(cross_module=cross_module)
            self.assertEqual(len(typed.as_dict()['functions']), 2)

    def test_explicit_authority_and_new_identity_reject_before_any_graph_entry(self):
        from hepta.hia_borrowed_cfg_modules import build_borrowed_cfg_workspace
        from hepta.hia_core_module_graph_native import NativeCoreModuleGraph
        from hepta.hia_borrowed_cfg_native import (
            BorrowedCfgImageSelection, PROFILE as current_profile,
            INPUT_SCHEMA, MAGIC, ELF_FLAGS, ABI_BYTES)
        self.assertEqual(current_profile, PROFILE)
        self.assertEqual(INPUT_SCHEMA, 'hepta.hia.borrow-json.v3')
        self.assertEqual(len(INPUT_SCHEMA.encode()), 24)
        self.assertEqual(MAGIC, int.from_bytes(b'HIABORC3', 'little'))
        self.assertEqual(ELF_FLAGS, int.from_bytes(b'HBC3', 'little'))
        self.assertEqual(ABI_BYTES, 256)
        destination = ROOT / 'not-created-borrowed-cfg-authority-test'
        self.assertFalse(destination.exists())
        options = {role + suffix: None for role in ('graph', 'object', 'linker', 'frontend')
                   for suffix in ('_manifest', '_manifest_sha256')}
        workspace = single_module_workspace(self.original, 'cfg_private', 'f35')
        with patch.object(NativeCoreModuleGraph, 'run',
                          side_effect=AssertionError('graph reached before authority rejection')), \
                patch.object(BorrowedCfgImageSelection, '__init__',
                             side_effect=AssertionError('byte owner reached before authority rejection')):
            for authority in (None, '', 'readonly', 'borrowed-readonly-mutbuf.v1',
                              'owned-exclusive-mutbuf.v0', 'unknown', True, 1):
                with self.subTest(authority=authority), self.assertRaisesRegex(ValueError, 'authority'):
                    build_borrowed_cfg_workspace(workspace, destination, entry='f35',
                                                memory_authority=authority, **options)
        self.assertFalse(destination.exists())
        # Real isolated CLI loading from outside the source tree. This invokes
        # only argparse --help, never compilation, selection or target entry.
        scripts = (
            'tools/build_hia_borrowed_cfg_module_object.py',
            'tools/build_hia_borrowed_cfg_module_frontend.py',
            'tools/build_hia_borrowed_cfg_module_linker.py',
            'tools/compile_hia_borrowed_cfg_modules.py',
        )
        with tempfile.TemporaryDirectory(prefix='hia-cfg-cli-source-') as outside:
            for script in scripts:
                with self.subTest(isolated_cli=script):
                    observed = subprocess.run(
                        [sys.executable, '-I', '-B', (ROOT / script).as_posix(), '--help'],
                        cwd=outside, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                        timeout=10, check=False)
                    self.assertEqual(observed.returncode, 0, observed.stderr.decode(errors='replace'))
                    self.assertEqual(observed.stderr, b'')
                    self.assertIn(b'usage:', observed.stdout)
                    self.assertIn(b'--help', observed.stdout)
            self.assertEqual(list(Path(outside).iterdir()), [])

    def test_public_fixture_preserves_all_three_bodies_and_nonentry_imports(self):
        from tools.hia_compiler_borrowed_cfg_workspace import compiler_borrowed_cfg_workspace
        originals = {fn['name']: fn for fn in self.original.as_dict()['functions']}
        for entry in ('f35', 'f38', 'f39'):
            workspace, provenance = compiler_borrowed_cfg_workspace(entry=entry)
            actual = {fn['name']: fn for row in workspace['modules']
                      for fn in row['core']['functions']}
            self.assertEqual(actual, originals)
            self.assertEqual(provenance['new_HIA_function_bodies'], [])
            self.assertEqual(provenance['cfg_profile'], CFG_PROFILE)
            self.assertEqual(provenance['compiler_source_sha256'], COMPILER_SHA256)
            self.assertFalse(provenance['executed'])
            self.assertFalse(provenance['f121_or_general_CFG_closed'])
            self.assertTrue(provenance['original_bodies_and_declarations_preserved'])
            self.assertEqual(provenance['f35_order'],
                             'read40-branch;zero-arm-write40-read24-write104;return0')
            for name, source in provenance['original_functions'].items():
                self.assertEqual(source['source_text'].encode(), self.spans[name])
            for row in workspace['modules']:
                self.assertNotIn('exports', row['core'])
            caller = next(row for row in workspace['modules']
                          if row['core']['functions'][0]['name'] == 'f35')
            self.assertEqual({row['alias']: row['symbol'] for row in caller['imports']},
                             {'f38': 'f38', 'f39': 'f39'})
            calls = [op['attrs']['function'] for block in actual['f35']['blocks']
                     for op in block['ops'] if op['op'] == 'call']
            self.assertEqual(calls, ['f39', 'f38', 'f39', 'f38'])
            self.assertNotIn('f38', [op['attrs']['function']
                             for op in actual['f35']['blocks'][0]['ops'] if op['op'] == 'call'])

class BorrowedCfgNativeTests(unittest.TestCase):
    """Five opt-in native controls; produced entries keep the original two-second owner."""
    @classmethod
    def setUpClass(cls):
        from tools.build_hia_json_preflight import build, admit_cold_build
        from hepta.hia_scalar_module_object_native import ModuleImageSelection
        from hepta.hia_borrowed_cfg_native import BorrowedCfgImageSelection

        cold_name = os.environ.get('HEPTA_HIA_BORROWED_CFG_COLD_REPORT')
        evidence_name = os.environ.get('HEPTA_HIA_BORROWED_CFG_FIXTURE_EVIDENCE')
        if not cold_name or not evidence_name:
            raise RuntimeError('matching complete-source cold and fresh finite-CFG-v3 evidence required')
        cls.folder = Path(evidence_name).absolute()
        if (cls.folder.exists() or cls.folder.is_symlink()
                or cls.folder.parent.resolve() != cls.folder.parent):
            raise RuntimeError('fresh ordinary finite borrowed CFG fixture directory required')
        cls.folder.mkdir(mode=0o700)
        cls.cold = Path(cold_name).absolute()
        cls.cold_raw = cls.cold.read_bytes()
        outer = json.loads(cls.cold_raw)
        nested = json.loads(Path(outer['nested_report']).read_bytes())
        cls.compiler = Path(nested['generations'][-1]['produced_image'])
        cls.source_map = admit_cold_build(cls.compiler.read_bytes(), cls.cold_raw)
        cls.options, cls.selected, cls.manifests = {}, {}, {}
        cls.extra_selected = []
        roles = {'object': 'borrowed-cfg-object',
                 'frontend': 'borrowed-cfg-module-frontend', 'linker': 'borrowed-cfg-linker'}
        for role, candidate in (
                ('graph', 'core-module-graph'),
                ('object', 'borrowed-cfg-module-object'),
                ('frontend', 'borrowed-cfg-module-frontend'),
                ('linker', 'borrowed-cfg-module-linker')):
            # build() retains the existing 20-second compiler child.
            manifest = build(cls.folder / ('build-' + role), cls.compiler, cls.cold,
                             candidate=candidate)
            digest = sha256(manifest.read_bytes()).hexdigest()
            cls.manifests[role] = (manifest.as_posix(), digest)
            cls.options[role + '_manifest'] = manifest.as_posix()
            cls.options[role + '_manifest_sha256'] = digest
            cls.selected[role] = (ModuleImageSelection('graph', manifest.as_posix(), digest)
                if role == 'graph' else BorrowedCfgImageSelection(roles[role], manifest.as_posix(), digest))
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
            'schema': 'hepta.audit.borrowed-cfg-native-selection.v3',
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
        for selected in (*cls.selected.values(), *cls.extra_selected):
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
        from hepta.hia_borrowed_cfg_native import (
            BorrowedCfgImageSelection, NativeBorrowedCfgModuleObject,
            NativeBorrowedCfgModuleFrontend, NativeBorrowedCfgModuleLinker)
        counts = {'graph': 0, 'module_frontend': 0, 'module_object': 0, 'borrowed_linker': 0}
        roles = {
            'graph': ('graph', NativeCoreModuleGraph),
            'borrowed-cfg-object': ('module_object', NativeBorrowedCfgModuleObject),
            'borrowed-cfg-module-frontend': ('module_frontend', NativeBorrowedCfgModuleFrontend),
            'borrowed-cfg-linker': ('borrowed_linker', NativeBorrowedCfgModuleLinker),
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
        stack.enter_context(patch.object(BorrowedCfgImageSelection, '__init__',
                                         observer(BorrowedCfgImageSelection.__init__)))
        return stack, counts

    def build_case(self, label, workspace, entry):
        from hepta.hia_borrowed_cfg_modules import build_borrowed_cfg_workspace
        from hepta.hia_borrowed_cfg_native import BUILD_PROFILE, packet_assembly
        folder = self.folder / label
        stack, counts = self.observed_entries()
        with stack, patch('hepta.hia_scalar_modules._module_packet',
                          side_effect=AssertionError('host packet fallback reached')), \
                patch('hepta.hia_scalar_modules._render_assembly_document',
                      side_effect=AssertionError('host assembly fallback reached')):
            image = build_borrowed_cfg_workspace(workspace, folder, entry=entry,
                        memory_authority=MEMORY_AUTHORITY, **self.options)
        record = json.loads((folder / 'build.json').read_bytes())
        wanted = {'graph': 1, 'module_frontend': len(workspace['modules']),
                  'module_object': len(workspace['modules']), 'borrowed_linker': 1}
        self.assertEqual(counts, wanted)
        self.assertEqual(record['native_entries'], wanted)
        self.assertEqual(record['schema'], 'hepta.hia.borrowed-cfg-module-build.v3')
        self.assertEqual(record['status'], 'NATIVE_BORROWED_CFG_MODULES_LINKED_UNEXECUTED')
        self.assertEqual(record['profile'], BUILD_PROFILE)
        self.assertEqual(record['cfg_profile'], CFG_PROFILE)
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
        storage_name = 'owned-cfg-' + label + '.bin'
        self.assertFalse(os.path.lexists(folder / storage_name))
        self.assertFalse(os.path.lexists(folder / (storage_name + '.before.json')))
        self.exclusive_bytes(folder / buffer_name, buffer)
        return {
            'schema': 'hepta.audit.owned-borrowed-cfg-fixture-request.v3',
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
            'schema': 'hepta.audit.independent-cfg-reference.v3',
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
            'schema': 'hepta.audit.parent-owned-cfg-observation.v3',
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
            self.assertEqual(observed['schema'], 'hepta.audit.owned-borrowed-cfg-full-u64.v3')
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



    def test_real_f35_both_branches_and_first_fault_preserve_actual_written_prefix(self):
        from tools.hia_compiler_borrowed_cfg_workspace import compiler_borrowed_cfg_workspace
        workspace, provenance = compiler_borrowed_cfg_workspace(entry='f35')
        folder, record = self.build_case('real-f35', workspace, 'f35')
        self.write_json(folder / 'real-compiler-provenance.json', provenance)
        self.assertEqual(len(record['modules']), 3)
        self.assertEqual(record['entry_abi']['parameters'], ['mutbuf', 'u64'])
        linked = verify_program(json.loads((folder / 'linked-core.json').read_bytes()))
        self.assertEqual(sum(len(fn['blocks']) for fn in linked.as_dict()['functions']), 5)
        for index, value in enumerate((0, 0x8000000000000001, MASK)):
            initial = cfg_buffer(108)
            trap, result, after = f35_oracle(initial, value)
            self.assertIsNone(trap)
            self.assertEqual(after[40:44], (value & 0xffffffff).to_bytes(4, 'little'))
            self.assertEqual(after[104:108], initial[24:28])
            self.owned_observe(folder, 'zero-arm-' + str(index), initial, [value],
                               expected=result, expected_after=after)
        for index, occupied in enumerate((1, 0x80000000, 0xffffffff)):
            initial = cfg_buffer(44, occupied=occupied)
            self.assertEqual(f35_oracle(initial, MASK), (None, 0, initial))
            # The short buffer proves the untaken zero arm never accesses 104.
            self.owned_observe(folder, 'nonzero-arm-' + str(index), initial, [MASK],
                               expected=0, expected_after=initial)
        for size in (0, 40, 43, 44, 104, 105, 106, 107):
            initial = cfg_buffer(size)
            trap, result, after = f35_oracle(initial, 0xfedcba9876543210)
            self.assertEqual(trap, 'bounds')
            self.assertIsNone(result)
            if size >= 44:
                self.assertEqual(after[40:44], b'\x10\x32\x54\x76')
                prefix = max(0, min(4, size - 104))
                self.assertEqual(after[104:104 + prefix], initial[24:24 + prefix])
            else:
                self.assertEqual(after, initial)
            self.owned_observe(folder, 'fault-' + str(size), initial, [0xfedcba9876543210],
                               trap=trap, expected_after=after)

    def test_original_word32_native_u64_inputs_and_low_to_high_boundary_writes(self):
        from tools.hia_compiler_borrowed_cfg_workspace import compiler_borrowed_cfg_workspace
        workspace, _ = compiler_borrowed_cfg_workspace(entry='f38')
        writer, _ = self.build_case('real-writer', workspace, 'f38')
        workspace, _ = compiler_borrowed_cfg_workspace(entry='f39')
        reader, _ = self.build_case('real-reader', workspace, 'f39')
        values = (0, 0x80000000, 0xffffffff, 0x100000000,
                  0x8000000000000001, 0x0123456789abcdef, MASK)
        for index, value in enumerate(values):
            offset = index % 3
            initial = b'\x5d' * (offset + 7)
            trap, _, after = word32_oracle(initial, offset, value)
            self.assertIsNone(trap)
            self.owned_observe(writer, 'word-' + str(index), initial, [offset, value],
                               expected=0, expected_after=after)
            self.owned_observe(reader, 'word-' + str(index), after, [offset],
                               expected=value & 0xffffffff, expected_after=after)
        for prefix in range(4):
            initial = b'\x59' * prefix
            trap, _, after = word32_oracle(initial, 0, 0xfedcba9876543210)
            self.assertEqual(after, b'\x10\x32\x54\x76'[:prefix])
            self.owned_observe(writer, 'short-' + str(prefix), initial, [0, 0xfedcba9876543210],
                               trap=trap, expected_after=after)
        for index, offset in enumerate((4, 1 << 63, MASK)):
            initial = b'\xc9' * 4
            trap, _, after = word32_oracle(initial, offset, MASK)
            self.assertEqual((trap, after), ('bounds', initial))
            self.owned_observe(writer, 'high-' + str(index), initial, [offset, MASK],
                               trap='bounds', expected_after=initial)
            self.owned_observe(reader, 'high-' + str(index), initial, [offset],
                               trap='bounds', expected_after=initial)

    def test_parallel_edge_slots_carry_full_u64_and_both_mutbuf_words(self):
        checked = parallel_edge_core()
        workspace = single_module_workspace(checked, 'cfg_parallel_edge', 'edge_mix')
        folder, record = self.build_case('parallel-edges', workspace, 'edge_mix')
        self.assertEqual(record['entry_abi']['parameters'], ['mutbuf', 'u64', 'u64', 'u64'])
        self.assertEqual(record['entry_abi']['logical_slot_bytes'], 16)
        # b1 has arity3, the entry and join have arity4; only entry must match
        # the function signature. Reordered/repeated scalars retain all64 bits.
        cases = (
            ('then', b'\x5a' * 3, 0, 2, 0x8000000000000001),
            ('else', b'\x5a' * 3, MASK, 2, 0x8000000000000001),
            ('then-high', b'\x5a' * 3, 0, 1, MASK),
            ('else-high', b'\x5a' * 3, 1 << 63, 1, MASK),
            ('then-prefix', b'\x5a' * 2, 0, 2, MASK),
            ('else-first-fault', b'\x5a' * 2, 1, 2, MASK),
            ('empty-then', b'', 0, 0, MASK),
            ('empty-else', b'', 1, 0, MASK),
        )
        for label, initial, flag, offset, value in cases:
            trap, result, after = parallel_edge_oracle(initial, flag, offset, value)
            if label == 'then-prefix':
                self.assertEqual((trap, after), ('bounds', b'\xff\x5a'))
            if label == 'else-first-fault':
                self.assertEqual((trap, after), ('bounds', initial))
            self.owned_observe(folder, label, initial, [flag, offset, value],
                               trap=trap, expected=result, expected_after=after)



    def test_actual_frontend_and_object_refuse_out_of_profile_cfg_and_keep_v2_closed(self):
        from hepta.hia_borrowed_cfg_native import INPUT_SCHEMA, MAGIC, packet_assembly, ELF_FLAGS
        frontend, emitter = self.selected['frontend'].native, self.selected['object'].native
        # A real successful packet/ET_REL positive precedes all raw negatives.
        valid = parallel_edge_core().as_dict()
        payload = {'schema': INPUT_SCHEMA, 'imports': [],
                   'exports': [{'local': 'edge_mix', 'symbol': 'edge_mix'}], 'core': valid}
        wire = json.dumps(payload, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
        packet = frontend.pack_module(wire)
        self.assertEqual(struct.unpack_from('<2Q', packet), (MAGIC, 3))
        obj = emitter.emit_module(packet)
        self.assertEqual(obj[:7], b'\x7fELF\x02\x01\x01')
        self.assertEqual(struct.unpack_from('<I', obj, 48)[0], ELF_FLAGS)
        self.exclusive_bytes(self.folder / 'raw-valid.packet.bin', packet)
        self.exclusive_bytes(self.folder / 'raw-valid.o', obj)
        self.assertTrue(packet_assembly(packet))
        for label, core_admitted, document in cfg_refusal_documents():
            with self.subTest(raw_case=label):
                if core_admitted:
                    verify_program(document)
                else:
                    with self.assertRaises(HIAProgramRejected):
                        verify_program(document)
                payload = {'schema': INPUT_SCHEMA, 'imports': [],
                           'exports': [{'local': 'target', 'symbol': 'target'}], 'core': document}
                wire = json.dumps(payload, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
                # No _finite_borrowed_cfg_source call here. The real HIA frontend
                # produces a frame, then the real HIA object parser must refuse it.
                packet = frontend.pack_module(wire)
                self.assertEqual(struct.unpack_from('<2Q', packet), (MAGIC, 3))
                body = packet_assembly(packet)
                self.exclusive_bytes(self.folder / ('raw-' + label + '.json'), wire)
                self.exclusive_bytes(self.folder / ('raw-' + label + '.packet.bin'), packet)
                self.exclusive_bytes(self.folder / ('raw-' + label + '.hepta'), body)
                with self.assertRaisesRegex(ValueError,
                        'outside first-mutbuf/u64 finite forward-CFG module profile') as refused:
                    emitter.emit_module(packet)
                # emit_module itself checks complete unchanged input and all
                # original A5 output bytes on INVALID before raising ValueError.
                self.write_json(self.folder / ('raw-' + label + '.refusal.json'), {
                    'schema': 'hepta.audit.borrowed-cfg-native-parse-refusal.v3',
                    'Core_admitted': core_admitted,
                    'native_packet_created': True, 'native_object_refused': True,
                    'upstream_python_finite_gate_used': False,
                    'error': str(refused.exception),
                    'packet_sha256': sha256(packet).hexdigest(),
                    'generated_target_executed': False,
                })
        # Use actual v2 packet AND v2 object owners: a foreign v3 magic failure
        # would not establish that the unchanged v2 one-block guard still holds.
        from tools.build_hia_json_preflight import build
        from hepta.hia_borrowed_write_native import (
            BorrowedWriteImageSelection, INPUT_SCHEMA as V2_SCHEMA, MAGIC as V2_MAGIC)
        legacy = {}
        for role, candidate in (('object', 'borrowed-write-module-object'),
                                ('frontend', 'borrowed-write-module-frontend')):
            manifest = build(self.folder / ('old-v2-' + role), self.compiler, self.cold,
                             candidate=candidate)
            selected = BorrowedWriteImageSelection(
                'borrowed-write-object' if role == 'object' else 'borrowed-write-module-frontend',
                manifest.as_posix(), sha256(manifest.read_bytes()).hexdigest())
            self.extra_selected.append(selected)
            self.assertIsInstance(selected.native._entry, ctypes._CFuncPtr)
            legacy[role] = selected
        original, _ = original_cfg_core()
        document = original.as_dict()
        payload = {'schema': V2_SCHEMA, 'imports': [],
                   'exports': [{'local': 'f35', 'symbol': 'f35'}], 'core': document}
        wire = json.dumps(payload, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
        packet = legacy['frontend'].native.pack_module(wire)
        self.assertEqual(struct.unpack_from('<2Q', packet), (V2_MAGIC, 2))
        self.exclusive_bytes(self.folder / 'old-v2-original-f35.packet.bin', packet)
        with self.assertRaisesRegex(ValueError, 'outside first-mutbuf/u64 single-block module profile'):
            legacy['object'].native.emit_module(packet)



    def test_authority_exclusive_storage_and_distinct_recursion_gates_remain_closed(self):
        from tools.hia_compiler_borrowed_cfg_workspace import compiler_borrowed_cfg_workspace
        from hepta.hia_borrowed_write_native import BorrowedWriteImageSelection
        from hepta.hia_borrowed_cfg_modules import build_borrowed_cfg_workspace
        manifest, digest = self.manifests['object']
        with self.assertRaisesRegex(ValueError, 'invalid writable borrowed image manifest'):
            BorrowedWriteImageSelection('borrowed-write-object', manifest, digest)
        workspace, _ = compiler_borrowed_cfg_workspace(entry='f35')
        folder, _ = self.build_case('authority', workspace, 'f35')
        initial = cfg_buffer(108)
        for label, change in (
                ('readonly', {'memory_authority': 'borrowed-readonly-mutbuf.v1'}),
                ('unknown', {'memory_authority': 'unknown'}),
                ('missing', {'memory_authority': None}),
                ('pointer', {'pointer': 0}),
                ('alias-slot', {'mutable_alias_slot': 1})):
            request = self.prepare_request(folder, label, initial, [MASK], {'mode': 'value', 'u64': 0})
            request.update(change)
            owned, stdout, stderr, _ = self.run_child(folder, label, request)
            self.assertEqual((owned['status'], owned['supervisor_returncode'], owned['returncode']),
                             ('QUALIFICATION_FAILED', 1, 1))
            self.assertEqual(stdout.read_bytes(), b'')
            self.assertTrue(stderr.read_bytes())
            self.assertFalse(os.path.lexists(folder / request['storage_name']))
            self.assertFalse(os.path.lexists(folder / (request['storage_name'] + '.before.json')))
            self.assertEqual((folder / request['buffer_name']).read_bytes(), initial)
        label = 'preexisting'
        request = self.prepare_request(folder, label, initial, [MASK], {'mode': 'value', 'u64': 0})
        existing = CANARY_BEFORE + b'\x42' * len(initial) + CANARY_AFTER
        self.exclusive_bytes(folder / request['storage_name'], existing)
        before, identity = self.read_owned_file(folder / request['storage_name'],
                                                (1 << 20) + 32, exact_mode=0o600)
        owned, stdout, stderr, _ = self.run_child(folder, label, request)
        self.assertEqual((owned['status'], owned['supervisor_returncode'], owned['returncode']),
                         ('QUALIFICATION_FAILED', 1, 1))
        self.assertEqual(stdout.read_bytes(), b'')
        self.assertTrue(stderr.read_bytes())
        after, after_identity = self.read_owned_file(folder / request['storage_name'],
                                                     (1 << 20) + 32, exact_mode=0o600)
        self.assertEqual((after, after_identity), (before, identity))
        self.assertFalse(os.path.lexists(folder / (request['storage_name'] + '.before.json')))
        self.assertEqual((folder / request['buffer_name']).read_bytes(), initial)
        # The whole Core validator types mutual calls. Separate native graph
        # and object check_calls guards reject cycles before linking/execution.
        for cross_module in (False, True):
            checked, cyclic = recursion_refusal_workspace(cross_module=cross_module)
            self.assertEqual(len(checked.as_dict()['functions']), 2)
            destination = self.folder / ('refuse-cross-cycle' if cross_module else 'refuse-local-cycle')
            stack, counts = self.observed_entries()
            message = ('module dependency cycle' if cross_module
                       else 'outside first-mutbuf/u64 finite forward-CFG module profile')
            with stack, self.assertRaisesRegex(ValueError, message) as rejected:
                build_borrowed_cfg_workspace(cyclic, destination, entry='cycle_a',
                    memory_authority=MEMORY_AUTHORITY, **self.options)
            wanted = {'graph': 1, 'module_frontend': 0 if cross_module else 1,
                      'module_object': 0 if cross_module else 1, 'borrowed_linker': 0}
            self.assertEqual(counts, wanted)
            self.assertFalse(destination.exists())
            self.write_json(self.folder / ('cross-cycle-refusal.json' if cross_module
                                           else 'local-cycle-refusal.json'), {
                'schema': 'hepta.audit.borrowed-cfg-cycle-build-refusal.v3',
                'Core_type_admitted': True, 'Core_proves_call_graph_acyclic': False,
                'refusal_layer': 'module_graph' if cross_module else 'object_check_calls',
                'native_entries': counts, 'error': str(rejected.exception),
                'linked_target_created': False, 'cyclic_target_executed': False,
                'two_second_owner_used_as_recursion_proof': False,
            })


if __name__ == '__main__':
    unittest.main()
