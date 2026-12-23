"""Actual native expansion/composition; development observations are not cold custody."""
from __future__ import annotations
import ast
import ctypes
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

from hepta.hia_agent_assembly import (
    HIAAssemblyRejected, assemble_program, render_assembly, _parse_assembly_document)
from tools.generate_hia_assembly_v2_frontend import SOURCE_PATH, document
from tools.generate_hia_agent_stdio import MAGIC, capabilities_bytes
from tools.build_hia_agent_stdio import DISPATCH, PACKER
from tools.qualify_hia_selfhost import build_seed, compile_stage, invoke, _require_native_loader_host
from tests.test_hia_agent_stdio import packed_reference, vm_window
from tests.test_hia_assembly_v2 import SOURCE

ROOT = Path(__file__).resolve().parents[1]
SIMPLE = ('hia-asm.v2 hepta.hia.program.v9 scalar\n'
          'fn identity(x:u8) -> (u8) effects() entry(first)\n'
          'block first(*)\nret(x)\nend\n')
SIMPLE_V1 = ('hia-asm.v1 hepta.hia.program.v9 scalar\n'
             'fn identity(x:u8) -> (u8) effects() entry(first)\n'
             'block first(x:u8)\nret(x)\nend\n').encode()


def escaped_word_programs(schema):
    """Reviewed bounded JSON spellings; native acceptance remains an original CI gate."""
    def constant(attrs):
        return (f'hia-asm.v2 {schema} escaped_constant\nexports(probe)\n'
                'fn probe() -> (u8) effects() entry(start)\nblock start(*)\n'
                f'value:u8 = const() {attrs}\nret(value)\nend\n')
    def call(name, spelling):
        return (f'hia-asm.v2 {schema} escaped_call\nexports(probe)\n'
                f'fn {name}(x:u8) -> (u8) effects() entry(start)\n'
                'block start(*)\nret(x)\nend\n'
                'fn probe(x:u8) -> (u8) effects() entry(start)\nblock start(*)\n'
                'result:u8 = call(x) {"\\u0066unction":"' + spelling + '"}\n'
                'ret(result)\nend\n')
    def loan(params, returns, origins, values):
        return (f'hia-asm.v2 {schema} escaped_loan\nexports(probe)\n'
                'fn probe(x:u8) -> (u8) effects() entry(start)\nblock start(*)\nret(x)\nend\n'
                f'fn identity({params}) -> ({returns}) effects() entry(start) return_loans({origins})\n'
                f'block start(*)\nret({values})\nend\n')
    long_name = 'h' + 'a' * 127
    return (
        ('key-first', constant(r'{"\u0076alue":1}')),
        ('key-all', constant(r'{"\u0076\u0061\u006c\u0075\u0065":1}')),
        ('key-mixed-hex', constant(r'{"va\u006Cue":1}')),
        ('key-negative-zero', constant(r'{ "\u0076alue" : -0 }')),
        ('callee-and-key', call('helper', r'\u0068elp\u0065r')),
        ('callee-128', call(long_name, r'\u0068' + 'a' * 126 + r'\u0061')),
        ('cast-mode', f'hia-asm.v2 {schema} escaped_mode\nexports(probe)\n'
         'fn probe(x:u16) -> (u8) effects() entry(start)\nblock start(*)\n'
         'result:u8 = int.cast(x) {"\\u006dode":"wr\\u0061p"}\nret(result)\nend\n'),
        ('loan-origin', loan('p:readbuf', 'readbuf', r'["\u0070"]', 'p')),
        ('loan-null-first', loan('p:readbuf,x:u8', 'u8,readbuf', r'[null,"\u0070"]', 'x,p')),
        ('loan-two', loan('p:readbuf,q:readbuf', 'readbuf,readbuf', r'["\u0070","q"]', 'p,q')),
    )


def rejected_escaped_word_programs(schema):
    valid = dict(escaped_word_programs(schema))
    constant = valid['key-first']
    def attrs(value):
        return constant.replace(r'{"\u0076alue":1}', value)
    call = valid['callee-and-key']
    loan = valid['loan-origin']
    return (
        ('duplicate-decoded-key', attrs(r'{"value":1,"\u0076alue":2}')),
        ('extra-attribute', attrs(r'{"\u0076alue":1,"note":2}')),
        ('wrong-key', attrs(r'{"\u0077alue":1}')),
        ('u8-boolean', attrs(r'{"\u0076alue":true}')),
        ('negative-double-zero', attrs(r'{"\u0076alue":-00}')),
        ('plus-zero', attrs(r'{"\u0076alue":+0}')),
        ('invalid-hex', attrs(r'{"\u00G6alue":1}')),
        ('truncated-escape', attrs(r'{"\u076alue":1}')),
        ('non-ascii-key', attrs(r'{"\u00e9alue":1}')),
        ('surrogate-key', attrs(r'{"\ud800alue":1}')),
        ('literal-backslash-key', attrs(r'{"\\u0076alue":1}')),
        ('raw-tab-key', attrs('{"va\tlue":1}')),
        ('absent-callee', call.replace(r'\u0068elp\u0065r', r'\u0061bsent')),
        ('non-ascii-callee', call.replace(r'\u0068elp\u0065r', r'\u00e9elper')),
        ('digit-first-callee', call.replace(r'\u0068elp\u0065r', r'\u0030helper')),
        ('reserved-callee', call.replace(r'\u0068elp\u0065r', r'\u005f_hia_private')),
        ('overlong-callee', call.replace(r'\u0068elp\u0065r', r'\u0068' + 'a' * 128)),
        ('absent-loan-origin', loan.replace(r'["\u0070"]', r'["\u0071"]')),
        ('scalar-loan-origin', valid['loan-null-first'].replace(r'[null,"\u0070"]', r'["x","\u0070"]')),
        ('missing-loan-origin', loan.replace(r'["\u0070"]', '[null]')),
    )


def _author_byte_fixture(path):
    """Run only the author's bounded byte functions as an inert Python fixture.

    No author module import, Core lowering, VM, native image or process occurs.
    The actual native four-image method below is the independent runtime gate.
    """
    module = ast.parse(path.read_text())
    values = {node.targets[0].id: ast.literal_eval(node.value) for node in module.body
              if isinstance(node, ast.Assign) and len(node.targets) == 1
              and isinstance(node.targets[0], ast.Name)
              and node.targets[0].id in ('SOURCE', 'LITERALS')}
    literals = {}
    for name, value in values['LITERALS'].items():
        raw = value.encode('ascii')
        assert len(raw) <= 24
        literals['L_' + name] = [len(raw), *(int.from_bytes(raw[i:i+8], 'little') for i in (0, 8, 16))]
    class Expand(ast.NodeTransformer):
        def visit_Call(self, node):
            node = self.generic_visit(node)
            args = []
            for arg in node.args:
                if isinstance(arg, ast.Name) and arg.id in literals:
                    args.extend(ast.Constant(value) for value in literals[arg.id])
                else:
                    args.append(arg)
            node.args = args
            return node
        def visit_FunctionDef(self, node):
            node = self.generic_visit(node)
            node.returns = None
            for arg in node.args.args:
                arg.annotation = None
            return node
    tree = Expand().visit(ast.parse(values['SOURCE']))
    assert all(isinstance(node, ast.FunctionDef) for node in tree.body)
    def byte(buffer, at):
        if type(at) is not int or not 0 <= at < len(buffer):
            raise AssertionError('byte fixture read outside buffer')
        return buffer[at]
    def store(buffer, at, value):
        if type(at) is not int or not 0 <= at < len(buffer):
            raise AssertionError('byte fixture write outside buffer')
        buffer[at] = value
    def load_word(buffer, at):
        if type(at) is not int or not 0 <= at <= len(buffer) - 8:
            raise AssertionError('word fixture read outside buffer')
        return int.from_bytes(buffer[at:at+8], 'little')
    def store_word(buffer, at, value):
        if type(at) is not int or not 0 <= at <= len(buffer) - 8:
            raise AssertionError('word fixture write outside buffer')
        buffer[at:at+8] = (value & ((1 << 64) - 1)).to_bytes(8, 'little')
    def fill_range(buffer, start, count, value):
        if not 0 <= start <= len(buffer) or not 0 <= count <= len(buffer) - start:
            raise AssertionError('fill fixture outside buffer')
        buffer[start:start+count] = bytes([value]) * count
    namespace = {'length': len, 'byte': byte, 'store': store, 'load_word': load_word,
                 'store_word': store_word, 'fill_range': fill_range}
    exec(compile(ast.fix_missing_locations(tree), str(path) + ':inert-byte-functions', 'exec'), namespace)
    return namespace


class AssemblyV2EscapedWordSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.functions = _author_byte_fixture(ROOT / 'tools/generate_hia_assembly_v2_frontend.py')

    def copied(self, raw, *, version=2, capacity=None, start=0, end=None):
        raw = raw.encode() if isinstance(raw, str) else raw
        if end is None:
            end = len(raw)
        output = bytearray(len(raw) + 1 if capacity is None else capacity)
        workspace = bytearray(128)
        self.functions['store_word'](workspace, 16, version)
        self.functions['copy'](raw, output, workspace, start, end)
        count = self.functions['load_word'](workspace, 0)
        status = self.functions['load_word'](workspace, 8)
        return status, bytes(output[:count])

    def test_all_hex_bytes_decode_only_the_existing_ascii_name_alphabet(self):
        accepted = set(b'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_0123456789')
        for value in range(256):
            for spelling in ('\\u00%02x' % value, '\\u00%02X' % value):
                raw = spelling.encode()
                self.assertEqual(self.functions['word_escape'](raw, 0, len(raw)), value if value in accepted else 0)
        self.assertEqual(len(accepted), 63)

    def test_keys_callees_modes_and_loan_origins_keep_decoded_json_semantics(self):
        values = (r'{"\u0076alue":1}', r'{"\u0066unction":"\u0068elper"}',
                  r'{"\u006dode":"wr\u0061p"}', r'[null,"\u0070","q"]')
        for value in values:
            status, actual = self.copied(value)
            self.assertEqual(status, 0)
            self.assertEqual(json.loads(actual), json.loads(value))
            self.assertNotIn(b'\\u00', actual)

    def test_each_legal_ascii_character_preserves_json_value(self):
        alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_0123456789'
        for char in alphabet:
            value = '"\\u%04x"' % ord(char)
            status, actual = self.copied(value)
            self.assertEqual((status, json.loads(actual)), (0, char))

    def test_double_backslash_and_escaped_quote_state_are_not_decoded(self):
        for value in (r'"\\u0070"', r'"\"\\u0070"', r'{"note":"\\u0070 #quoted"}'):
            self.assertEqual(self.copied(value), (0, value.encode()))
        value = r'{"note":"\"\u0070"}'
        status, actual = self.copied(value)
        self.assertEqual((status, json.loads(actual)), (0, json.loads(value)))

    def test_unsupported_and_invalid_escapes_remain_for_semantic_refusal(self):
        for spelling in (r'\u0000', r'\u0020', r'\u0022', r'\u005c', r'\u007f',
                         r'\u00e9', r'\u20ac', r'\ud800', r'\u00G0', r'\u001',
                         r'\U0070', r'\n', r'\t', r'\/'):
            value = '"' + spelling + '"'
            self.assertEqual(self.copied(value), (0, value.encode()))

    def test_raw_controls_inside_strings_are_not_repaired(self):
        value = '{"note":"a\tb"}'
        self.assertEqual(self.copied(value), (0, value.encode()))
        with self.assertRaises(json.JSONDecodeError):
            json.loads(self.copied(value)[1])

    def test_v1_passthrough_retains_every_original_byte(self):
        raw = b'\t{"\\u0076alue":1,"note":"\\u0070"}\r\n'
        self.assertEqual(self.copied(raw, version=0), (0, raw))
        self.assertEqual(self.copied(raw, version=1), (0, raw))

    def test_escaped_value_key_keeps_explicit_negative_zero_shape(self):
        for key in ('"value"', r'"\u0076alue"', r'"\u0076\u0061\u006C\u0075\u0065"'):
            raw = ('const( ) \t{ ' + key + ' \t: -0 }').encode()
            at = self.functions['explicit_zero'](raw, 0, len(raw))
            self.assertGreater(at, 0)
            self.assertEqual(raw[at:at+2], b'-0')

    def test_negative_zero_does_not_accept_extra_duplicate_or_invalid_shape(self):
        for attrs in (r'{"\u0076alue":-00}', r'{"\u0076alue":+0}',
                      r'{"\u0076alue":"-0"}', r'{"\u0076alue":-0,"note":1}',
                      r'{"value":-0,"\u0076alue":-0}', r'{"\u0077alue":-0}'):
            raw = ('const() ' + attrs).encode()
            self.assertEqual(self.functions['explicit_zero'](raw, 0, len(raw)), 0)

    def test_quoted_word_requires_exact_length_and_closing_quote(self):
        literal = b'value'
        args = [len(literal), *(int.from_bytes(literal[i:i+8], 'little') for i in (0, 8, 16))]
        for raw in (b'"value"', br'"\u0076alue"'):
            self.assertEqual(self.functions['quoted_word'](raw, 0, len(raw), *args), len(raw))
            for end in range(len(raw)):
                self.assertEqual(self.functions['quoted_word'](raw, 0, end, *args), 0)
        for raw in (b'"valuex"', b'"valu"', b'value', br'"\u0076aluex"'):
            self.assertEqual(self.functions['quoted_word'](raw, 0, len(raw), *args), 0)

    def test_escape_decoding_does_not_read_outside_declared_range(self):
        raw = br'"\u0070"tail'
        for end in range(7):
            self.assertEqual(self.copied(raw, end=end), (0, raw[:end]))
        self.assertEqual(self.copied(raw, end=7), (0, b'"p'))
        self.assertEqual(self.copied(raw, end=8), (0, b'"p"'))

    def test_output_capacity_and_original_one_mib_ceiling_remain(self):
        self.assertEqual(self.copied(br'"\u0070"', capacity=2), (0xfffffffe, b'"p'))
        self.assertEqual(self.copied(br'"\u0070"', capacity=3), (0, b'"p"'))
        workspace, output = bytearray(128), bytearray(1048577)
        self.functions['store_word'](workspace, 0, 1048576)
        self.functions['append'](output, workspace, 65)
        self.assertEqual(self.functions['load_word'](workspace, 8), 0xfffffffe)
        self.assertEqual(self.functions['load_word'](workspace, 0), 1048576)
        self.assertEqual(output[-1], 0)

    def test_positive_fixture_quoted_words_all_reach_plain_ascii(self):
        for schema in ('hepta.hia.program.v8', 'hepta.hia.program.v9'):
            cases = escaped_word_programs(schema)
            self.assertEqual(len(cases), 10)
            for label, source in cases:
                status, copied = self.copied(source)
                self.assertEqual(status, 0, label)
                self.assertNotIn(b'\\u00', copied, label)
            self.assertEqual(len(rejected_escaped_word_programs(schema)), 20)

    def test_decoded_duplicate_keys_are_never_merged(self):
        value = r'{"value":1,"\u0076alue":2}'
        status, actual = self.copied(value)
        self.assertEqual(status, 0)
        self.assertEqual(json.loads(actual, object_pairs_hook=list), [('value', 1), ('value', 2)])

    def test_unquoted_escape_is_not_promoted_to_an_identifier(self):
        value = br'call \u0068elper(x)'
        self.assertEqual(self.copied(value), (0, value))

    def test_decoded_names_are_not_truncated_to_the_identifier_bound(self):
        value = '"\\u0068' + 'a' * 128 + '"'
        status, actual = self.copied(value)
        self.assertEqual(status, 0)
        self.assertEqual(json.loads(actual), 'h' + 'a' * 128)
        self.assertEqual(len(json.loads(actual)), 129)

class AssemblyV2NativeSourceTests(unittest.TestCase):
    def test_checked_in_hia_source_and_independent_core_vm(self):
        self.assertEqual(SOURCE_PATH.read_text(), render_assembly(document()))
        for start in range(0, len(SIMPLE_V1) + 1, 64):
            count = min(64, len(SIMPLE_V1) + 1 - start)
            result, raw = vm_window(SOURCE_PATH, SIMPLE.encode(), workspace=bytes(128),
                capacity=len(SIMPLE_V1) + 1, start=start, count=count,
                schema='hepta.hia.program.v9')
            self.assertEqual(result, len(SIMPLE_V1))
            self.assertEqual(raw, (SIMPLE_V1 + b'\xa5')[start:start+count])


class AssemblyV2NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _require_native_loader_host()
        cls.temporary = tempfile.TemporaryDirectory(prefix='hia-native-v2-')
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.root = Path(cls.temporary.name)
        selected = os.environ.get('HEPTA_HIA_ASSEMBLY_V2_DEVELOPMENT_COMPILER')
        if selected:
            cls.compiler = Path(selected)
        else:
            seed, _ = build_seed(cls.root)
            cls.compiler, _ = compile_stage(cls.root, 'B1', seed,
                (ROOT/'examples/hia_bootstrap/selfhost.hepta').read_bytes(), image_format='shared')
        cls.frontend, cls.receipt = compile_stage(
            cls.root, 'assembly-frontend', cls.compiler, SOURCE_PATH.read_bytes())
        cls.serial = 0

    def expand(self, source, *, capacity=1048576, workspace_size=128):
        type(self).serial += 1
        raw = source.encode() if isinstance(source, str) else source
        report, output = invoke(self.root, 'expand-'+str(self.serial), self.frontend, raw,
            capacity=capacity, workspace_size=workspace_size, workspace_fill=165)
        self.assertEqual(report['status'], 'returned', report)
        self.assertEqual(report['forbidden_compiler_modules_loaded'], [])
        self.assertTrue(report['source_unchanged'])
        status = report['core_u32']
        return status, output[:status] if 0 < status <= capacity else b''

    def test_all_conveniences_preserve_exact_core_and_native_machine_bytes(self):
        variants = [SOURCE, SOURCE.replace('hepta.hia.program.v9','hepta.hia.program.v8'),
                    SOURCE.replace('\n','\r\n'), '# 中文说明 🧩\n'+SOURCE,
                    SOURCE.replace('x:u8',' x : u8 ').replace('start(*)','start( * )'),
                    SOURCE.replace('const 3','const -0'), SOURCE.rstrip('\n'),
                    SOURCE.replace(' ','\t'), '\t\n'+SOURCE+' \t\n',
                    SOURCE.replace('const 3','const( ) \t{ \t"value"\t: \t-0 \t}')]
        for source in variants:
            with self.subTest(source=source[:80]):
                status, raw = self.expand(source)
                self.assertEqual(status, len(raw))
                self.assertTrue(raw.startswith(b'hia-asm.v1 '))
                self.assertEqual(assemble_program(raw).canonical_bytes,
                                 assemble_program(source).canonical_bytes)
        _, raw = self.expand(SOURCE)
        actual, _ = compile_stage(self.root,'expanded-program',self.compiler,raw)
        canonical, _ = compile_stage(self.root,'canonical-program',self.compiler,
            render_assembly(assemble_program(SOURCE)).encode())
        self.assertEqual(actual.read_bytes(),canonical.read_bytes())
        shared = self.root/'program.so'
        subprocess.run(['ld','-shared','-o',str(shared),str(actual)],check=True,capture_output=True)
        library = ctypes.CDLL(str(shared))
        transform = library.transform
        transform.argtypes, transform.restype = [ctypes.c_uint8], ctypes.c_uint8
        for value in range(256):
            self.assertEqual(transform(value),(value+3)&255)

    def test_hash_and_escaped_quotes_inside_attribute_strings_are_unchanged(self):
        for note in ('#quoted','escaped " #quoted','backslash \\ #quoted','\"#\"\\','tab\t#quoted'):
            attrs=json.dumps({'value':3,'note':note},separators=(',',':'))
            source=SOURCE.replace('three:u8 = const 3','three:u8 = const() '+attrs+' # comment')
            _,raw=self.expand(source)
            self.assertEqual(_parse_assembly_document(raw),_parse_assembly_document(source))
            self.assertEqual(_parse_assembly_document(raw)['functions'][0]['blocks'][0]['ops'][0]['attrs']['note'],note)
        invalid=SOURCE.replace('three:u8 = const 3',
            'three:u8 = const() {"value":3,"note":"raw\t#quoted"}')
        _,raw=self.expand(invalid)
        self.assertIn(b'"raw\t#quoted"',raw)
        with self.assertRaises(HIAAssemblyRejected): assemble_program(raw)

    def test_function_formals_and_all_literal_spellings(self):
        source = '''hia-asm.v2 hepta.hia.program.v9 literals
exports(use)
fn pair(x:i8) -> (i8,bool,unit) effects() entry(begin)
block begin(*)
yes:bool = const true
no:bool = const false
nil:unit = const null
ret(x,yes,nil)
end
fn no_result() -> () effects() entry(empty)
block empty(*)
ret()
end
fn use() -> (i8) effects() entry(start)
block start(*)
_ = call no_result()
minus:i8 = const -128
number:i8,flag:bool,nil:unit = call pair(minus)
ret(number)
end
'''
        _, raw = self.expand(source)
        self.assertIn(b'block start()\n',raw)
        self.assertIn(b'block begin(x:i8)\n',raw)
        self.assertEqual(assemble_program(raw).canonical_bytes,assemble_program(source).canonical_bytes)
        compile_stage(self.root,'multi-literal-program',self.compiler,raw)

    def test_lexical_and_convenience_negative_controls(self):
        invalid = [SOURCE.replace('const 3','const 03'), SOURCE.replace('const 3','const -03'),
                   SOURCE.replace('const 3','const -00'), SOURCE.replace('const 3','const +0'),
                   SOURCE.replace('const 3','const +3'), SOURCE.replace('const 3','const 3.0'),
                   SOURCE.replace('three:u8 = const 3','three = const 3'),
                   SOURCE.replace('entry(start)','entry(other)',1),
                   SOURCE.replace('block start(*)','block other(*)',1),
                   SOURCE.replace('call helper(x)','call helper (x)'),
                   SOURCE.replace('call helper(x)','call helper(x,)'),
                   SOURCE.replace('effects() ','',1), SOURCE.replace('hia-asm.v2','hia-asm.v1'),
                   SOURCE.replace('hia-asm.v2','hia-asm.v3'),
                   SOURCE+'\x00', SOURCE+'\ufeff', SOURCE+'\rX']
        for source in invalid:
            with self.subTest(source=source[:90]):
                with self.assertRaises(HIAAssemblyRejected): assemble_program(source)
                self.assertEqual(self.expand(source),(0xffffffff,b''))
        for suffix in (b'\x80',b'\xc0\x80',b'\xed\xa0\x80',b'\xf4\x90\x80\x80',b'\xe2\x82'):
            self.assertEqual(self.expand(SOURCE.encode()+b'# invalid '+suffix),(0xffffffff,b''))

    def test_native_semantic_checker_still_refuses_undeclared_calls_and_bad_types(self):
        for index,source in enumerate((SOURCE.replace('call helper(x)','call absent(x)'),
                                       SOURCE.replace('three:u8 = const 3','three:u8 = const true'))):
            status,raw=self.expand(source)
            self.assertEqual(status,len(raw))
            report,_=invoke(self.root,'semantic-refusal-'+str(index),self.compiler,raw)
            self.assertEqual(report['status'],'returned')
            self.assertGreater(report['core_u32'],1048576)

    def test_bounds_and_v1_wire_passthrough(self):
        original=SIMPLE_V1+b' '*(1048576-len(SIMPLE_V1))
        self.assertEqual(self.expand(original),(1048576,original))
        self.assertEqual(self.expand(SIMPLE,capacity=len(SIMPLE_V1)-1),(0xfffffffe,b''))
        self.assertEqual(self.expand(SIMPLE,workspace_size=127),(0xfffffffd,b''))
        for source in (SIMPLE+'#'+'x'*16384,SIMPLE+'\n'*16384):
            self.assertEqual(self.expand(source),(0xfffffffe,b''))

    def test_four_image_native_agent_accepts_v2_without_host_tools(self):
        images=[]
        for label,path in [('dispatch',DISPATCH),('json',ROOT/'examples/hia_bootstrap/core_json_frontend.hepta')]:
            image,_=compile_stage(self.root,'agent-'+label,self.compiler,path.read_bytes())
            images.append(image.read_bytes())
        images.extend((self.frontend.read_bytes(),self.compiler.read_bytes()))
        packer,_=compile_stage(self.root,'agent-packer',self.compiler,PACKER.read_bytes())
        frame=struct.pack('<6Q',MAGIC,*(len(raw) for raw in images),1)+b''.join(images)
        self.assertLessEqual(len(frame),1048576)
        report,output=invoke(self.root,'agent-pack',packer,frame)
        self.assertEqual(report['status'],'returned')
        self.assertLessEqual(report['core_u32'],1048576)
        executable=self.root/'hia-native'
        executable.write_bytes(output[:report['core_u32']]);executable.chmod(0o700)
        self.assertEqual(executable.read_bytes(),packed_reference(*images,profile=1))
        def run(command,payload=b''):
            return subprocess.run([str(executable),command],input=payload,capture_output=True,
                                  timeout=20,env={'PATH':'','LANG':'C'})
        cap=run('capabilities')
        self.assertEqual((cap.returncode,cap.stderr),(0,b''))
        self.assertEqual(json.loads(cap.stdout),{**json.loads(capabilities_bytes()),'build_profile':1})
        assembled=run('assemble',SOURCE.encode())
        self.assertEqual((assembled.returncode,assembled.stderr),(0,b''))
        canonical=run('assemble',render_assembly(assemble_program(SOURCE)).encode())
        self.assertEqual(assembled.stdout,canonical.stdout)
        negative_zero=SOURCE.replace('const 3','const -0')
        zero_native=run('assemble',negative_zero.encode())
        zero_canonical=run('assemble',render_assembly(assemble_program(negative_zero)).encode())
        self.assertEqual((zero_native.returncode,zero_native.stderr),(0,b''))
        self.assertEqual((zero_canonical.returncode,zero_canonical.stderr),(0,b''))
        self.assertEqual(zero_native.stdout,zero_canonical.stdout)
        for variant in (SOURCE.rstrip('\n'),SOURCE.replace('\n','\r\n'),
                        SOURCE.replace(' ','\t'),'\t\n'+SOURCE+' \t\n'):
            with self.subTest(whitespace=repr(variant[:60])):
                actual=run('assemble',variant.encode())
                self.assertEqual((actual.returncode,actual.stderr),(0,b''))
                self.assertEqual(actual.stdout,assembled.stdout)
        # The native integer domain includes both pointer-width spellings.
        # Keep the original eight test methods while exercising every width
        # through the actual frontend + compiler, not only the hosted parser.
        integers=(('u8',8,False),('u16',16,False),('u32',32,False),('u64',64,False),
                  ('usize',64,False),('i8',8,True),('i16',16,True),('i32',32,True),
                  ('i64',64,True),('isize',64,True))
        for schema in ('hepta.hia.program.v8','hepta.hia.program.v9'):
            for typ,width,signed in integers:
                low=-(1<<(width-1)) if signed else 0
                high=(1<<(width-1))-1 if signed else (1<<width)-1
                def literal_source(spelling, explicit=False):
                    instruction=('const() {"value": '+spelling+'}' if explicit
                                 else 'const '+spelling)
                    return (f'hia-asm.v2 {schema} literal_{typ}\nexports(probe)\n'
                            f'fn probe() -> ({typ}) effects() entry(start)\nblock start(*)\n'
                            f'value:{typ} = {instruction}\nret(value)\nend\n')
                for explicit in (False,True):
                    for spelling in dict.fromkeys(('0','-0',str(low),str(high))):
                        with self.subTest(schema=schema,type=typ,literal=spelling,explicit=explicit):
                            source=literal_source(spelling,explicit)
                            admitted=assemble_program(source)
                            actual=run('assemble',source.encode())
                            expected=run('assemble',render_assembly(admitted).encode())
                            self.assertEqual((actual.returncode,actual.stderr),(0,b''))
                            self.assertEqual((expected.returncode,expected.stderr),(0,b''))
                            self.assertEqual(actual.stdout,expected.stdout)
                    for spelling in ('-00','+0',str(low-1),str(high+1)):
                        with self.subTest(schema=schema,type=typ,rejected=spelling,explicit=explicit):
                            source=literal_source(spelling,explicit)
                            with self.assertRaises(HIAAssemblyRejected): assemble_program(source)
                            actual=run('assemble',source.encode())
                            self.assertEqual((actual.returncode,actual.stdout),(2,b''))
        core=assemble_program(SOURCE).canonical_bytes
        from_json=run('compile',core)
        self.assertEqual((from_json.returncode,from_json.stderr),(0,b''))
        self.assertEqual(from_json.stdout,assembled.stdout)
        rendered=run('render-assembly',core)
        self.assertEqual((rendered.returncode,rendered.stderr),(0,b''))
        self.assertEqual(assemble_program(rendered.stdout).canonical_bytes,core)
        checked=run('check-assembly',SOURCE.encode())
        self.assertEqual((checked.returncode,checked.stderr),(0,b''))
        self.assertFalse(json.loads(checked.stdout)['machine_code_published'])
        for source in (SOURCE.replace('const 3','const 03'),SOURCE.replace('call helper(x)','call missing(x)'),
                       SOURCE.replace('entry(start)','entry(other)',1),SOURCE+'\x00'):
            rejected=run('assemble',source.encode())
            self.assertEqual((rejected.returncode,rejected.stdout),(2,b''))
            self.assertEqual(json.loads(rejected.stderr)['category'],'input_or_semantic')

        # Equivalent escaped JSON words must pass the same four-image path.
        # These calls retain the original timeout, environment and output guards.
        for schema in ('hepta.hia.program.v8', 'hepta.hia.program.v9'):
            for label, source in escaped_word_programs(schema):
                with self.subTest(escaped=label, schema=schema):
                    admitted = assemble_program(source)
                    canonical = render_assembly(admitted)
                    self.assertEqual(assemble_program(canonical).canonical_bytes, admitted.canonical_bytes)
                    actual = run('assemble', source.encode())
                    expected = run('assemble', canonical.encode())
                    self.assertEqual((actual.returncode, actual.stderr), (0, b''))
                    self.assertEqual((expected.returncode, expected.stderr), (0, b''))
                    self.assertEqual(actual.stdout, expected.stdout)
                    checked = run('check-assembly', source.encode())
                    self.assertEqual((checked.returncode, checked.stderr), (0, b''))
                    self.assertFalse(json.loads(checked.stdout)['machine_code_published'])
            for label, source in rejected_escaped_word_programs(schema):
                with self.subTest(rejected_escape=label, schema=schema):
                    with self.assertRaises(HIAAssemblyRejected):
                        assemble_program(source)
                    for command in ('assemble', 'check-assembly'):
                        rejected = run(command, source.encode())
                        self.assertEqual((rejected.returncode, rejected.stdout), (2, b''))
                        self.assertEqual(json.loads(rejected.stderr)['category'], 'input_or_semantic')
        v1 = dict(escaped_word_programs('hepta.hia.program.v9'))['key-first']
        v1 = v1.replace('hia-asm.v2', 'hia-asm.v1').replace('block start(*)', 'block start()')
        for command in ('assemble', 'check-assembly'):
            rejected = run(command, v1.encode())
            self.assertEqual((rejected.returncode, rejected.stdout), (2, b''))
            self.assertEqual(json.loads(rejected.stderr)['category'], 'input_or_semantic')


if __name__ == '__main__':
    unittest.main()
