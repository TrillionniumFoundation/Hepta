"""Actual native expansion/composition; development observations are not cold custody."""
from __future__ import annotations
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
                (ROOT/'examples/hia_bootstrap/selfhost.hepta').read_bytes(), image_format='seed-shared')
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

    def test_bare_final_carriage_return_is_refused_before_output(self):
        for source in (SIMPLE.rstrip("\n")+"\r", SIMPLE+"\r",
                       SIMPLE.replace("\n", "\r", 1)):
            with self.subTest(source=repr(source[-30:])):
                raw = source.encode()
                type(self).serial += 1
                report, output = invoke(self.root, "cr-refusal-"+str(self.serial), self.frontend, raw,
                                        capacity=256, workspace_size=128, workspace_fill=165)
                self.assertEqual((report["status"], report["abi_status"], report["core_u32"]),
                                 ("returned", 0, 0xffffffff))
                self.assertTrue(report["source_unchanged"])
                self.assertEqual(output, b"\xa5"*256)
        for valid in (SIMPLE.rstrip("\n"), SIMPLE.replace("\n", "\r\n")):
            self.assertEqual(self.expand(valid), (len(SIMPLE_V1), SIMPLE_V1))
        # The explicit v1 normalizer remains the historical wire passthrough.
        raw = SIMPLE_V1.rstrip(b"\n") + b"\r"
        self.assertEqual(self.expand(raw), (len(raw), raw))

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

    def test_lexical_normalization_is_distinct_from_native_compiler_admission(self):
        canonical = render_assembly(assemble_program(SOURCE)).encode()
        for version, source in ((1, canonical), (2, SOURCE.encode())):
            expected_core = assemble_program(source).canonical_bytes
            variants = {
                'plain': (source, True, True),
                'unicode-token': (source.replace(b'fn ', 'fn\u2003'.encode()), version == 1, False),
                'unicode-header': (source.replace(f'hia-asm.v{version} '.encode(),
                    f'hia-asm.v{version}\u2003'.encode()), False, False),
                'tab': (b'\t' + source, True, version == 2),
                'crlf': (source.replace(b'\n', b'\r\n'), True, version == 2),
                'terminal-cr': (source.rstrip(b'\n') + b'\r', version == 1, False)}
            for label, (variant, expands, admitted) in variants.items():
                with self.subTest(version=version, label=label):
                    if label == 'terminal-cr':
                        with self.assertRaises(HIAAssemblyRejected):
                            assemble_program(variant)
                    else:
                        self.assertEqual(assemble_program(variant).canonical_bytes, expected_core)
                    status, raw = self.expand(variant)
                    self.assertEqual(status <= 1048576, expands)
                    if not expands:
                        self.assertEqual(raw, b'')
                        continue
                    if version == 1:
                        self.assertEqual(raw, variant)
                    self.assertEqual(status, len(raw))
                    report, _ = invoke(self.root, f'lexical-admission-{version}-{label}', self.compiler, raw)
                    self.assertEqual(report['status'], 'returned')
                    self.assertEqual(0 < report['core_u32'] <= 1048576, admitted)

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


if __name__ == '__main__':
    unittest.main()
