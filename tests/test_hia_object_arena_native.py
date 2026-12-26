"""Complete ELF bytes, original profile rejection, and actual selected entry."""
from __future__ import annotations

import ast
import ctypes
from hashlib import sha256
import itertools
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_machine_elf as elf
from hepta import hia_object_arena_native as arena

ROOT = Path(__file__).resolve().parents[1]
CODE = b'\xe8\0\0\0\0\xc3\xb8\x25\0\0\0\xc3'
SYMBOLS = [dict(name='answer', offset=0, size=6, **{'global':True}),
           dict(name='local_impl', offset=6, size=6, **{'global':False})]
RELOCATIONS = [dict(offset=1, symbol='local_impl', type=4, addend=-4)]


def raw_call(entry, wire, output_size, workspace_size):
    source = ctypes.create_string_buffer(wire, max(1,len(wire)))
    output = ctypes.create_string_buffer(b'\xa5'*(output_size+32), output_size+32)
    workspace = ctypes.create_string_buffer(b'\x5a'*(workspace_size+32), workspace_size+32)
    before = (source.raw,output.raw,workspace.raw)
    status = entry(source,len(wire),ctypes.byref(output,16),output_size,
                   ctypes.byref(workspace,16),workspace_size)
    return status,before,(source.raw,output.raw,workspace.raw)


def malformed_packets():
    wire,out,work = arena.packet(CODE,SYMBOLS,RELOCATIONS)
    rows = [(value,arena.ABI_REFUSAL) for value in (b'',wire[:79],wire[:-1],wire+b'\0')]
    for offset,value in ((0,0),(8,len(wire)-1),(24,1<<63),(32,0),(40,1<<63),
                         (48,1<<63),(64,1),(72,1),(80,1),(88,193)):
        raw=bytearray(wire);raw[offset:offset+8]=value.to_bytes(8,'little')
        rows.append((bytes(raw),0xffffff03 if offset in (32,40) else arena.ABI_REFUSAL))
    return rows,out,work


def invalid_descriptions():
    rows=[]
    for changed in (dict(SYMBOLS[0],offset=True),dict(SYMBOLS[0],size=0),
                    dict(SYMBOLS[0],size=len(CODE)+1),dict(SYMBOLS[0],name='bad-name'),
                    dict(SYMBOLS[0],name='9bad'),dict(SYMBOLS[0],name='é'),
                    dict(SYMBOLS[0],name=''),dict(SYMBOLS[0],**{'global':1})):
        rows.append((CODE,[changed,SYMBOLS[1]],RELOCATIONS))
    rows += [(CODE,[SYMBOLS[0],dict(SYMBOLS[1],name='answer')],RELOCATIONS),
             (CODE,[SYMBOLS[0],dict(SYMBOLS[1],offset=5)],RELOCATIONS)]
    for changed in (dict(RELOCATIONS[0],offset=0),dict(RELOCATIONS[0],offset=True),
                    dict(RELOCATIONS[0],type=True),dict(RELOCATIONS[0],type=2),
                    dict(RELOCATIONS[0],addend=-3),dict(RELOCATIONS[0],symbol='bad.name')):
        rows.append((CODE,SYMBOLS,[changed]))
    rows.append((b'\x90'+CODE[1:],SYMBOLS,RELOCATIONS))
    rows.append((CODE,SYMBOLS,RELOCATIONS*2))
    return rows


class ObjectArenaSourceTests(unittest.TestCase):
    def test_original_generation_limits_and_no_python_elf_output_path(self):
        from tools.generate_hia_object_arena import document
        from hepta.hia_agent_assembly import assemble_program,render_assembly
        raw=(ROOT/arena.SOURCE_NAME).read_bytes()
        self.assertEqual(raw,render_assembly(document()).encode())
        core=assemble_program(raw).as_dict()
        self.assertEqual(core['schema'],'hepta.hia.program.v9')
        blocks=[block for function in core['functions'] for block in function['blocks']]
        self.assertLessEqual(len(raw),1<<20)
        self.assertLessEqual(len(raw.splitlines()),16384)
        self.assertLessEqual(len(core['functions']),128)
        self.assertLessEqual(len(blocks),1536)
        self.assertLessEqual(sum(len(block['ops'])+1 for block in blocks),8192)
        self.assertTrue(all(len(f['params'])<=16 and len(f['blocks'])<=256 for f in core['functions']))
        adapter=ast.parse((ROOT/'hepta/hia_object_arena_native.py').read_bytes())
        calls=[n for n in ast.walk(adapter) if isinstance(n,ast.Call)]
        self.assertFalse(any(isinstance(n.func,ast.Name) and n.func.id=='sorted' for n in calls))
        self.assertFalse(any(isinstance(n.func,ast.Attribute) and n.func.attr in ('pack','pack_into') for n in calls))

    def test_exact_type_snapshot_never_invokes_foreign_numeric_protocols(self):
        events=[]
        class Foreign:
            def __index__(self):
                events.append('index');raise AssertionError('foreign numeric protocol entered')
            def __int__(self):
                events.append('int');raise AssertionError('foreign numeric protocol entered')
        wire,_,_=arena.packet(CODE,[dict(SYMBOLS[0],offset=Foreign()),SYMBOLS[1]],RELOCATIONS)
        self.assertEqual(events,[])
        self.assertIs(type(wire),bytes)
        with self.assertRaises(elf.MachineObjectError):
            arena.packet(CODE,SYMBOLS,RELOCATIONS,text_alignment=Foreign())
        self.assertEqual(events,[])

    def test_unqualified_cold_is_refused_without_creating_build_output(self):
        from tools.build_hia_object_arena import build
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'compiler').write_bytes(b'not qualified')
            (root/'cold').write_text('{"status":"DEVELOPMENT_ONLY"}')
            with self.assertRaisesRegex(ValueError,'completed matching-source cold'):
                build(root/'must-not-exist',root/'compiler',root/'cold')
            self.assertFalse((root/'must-not-exist').exists())

    def test_original_string_subclass_record_keys_keep_the_same_packet(self):
        class Key(str):
            pass
        symbols=[{Key(key):value for key,value in row.items()} for row in SYMBOLS]
        relocations=[{Key(key):value for key,value in row.items()} for row in RELOCATIONS]
        self.assertTrue(all(type(row) is dict and all(type(key) is Key for key in row)
                            for row in symbols+relocations))
        self.assertEqual(arena.packet(CODE,symbols,relocations),
                         arena.packet(CODE,SYMBOLS,RELOCATIONS))
        self.assertEqual(elf._reference_write_elf_object(CODE,symbols,relocations),
                         elf._reference_write_elf_object(CODE,SYMBOLS,RELOCATIONS))


class ObjectArenaVMTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program_runtime import _Machine,_Owner,_View
        cls.program=assemble_program((ROOT/arena.SOURCE_NAME).read_bytes())
        cls.observations=[]
        def entry(source,size,output,output_size,workspace,workspace_size):
            owners=[_Owner(-1,bytearray(ctypes.string_at(source,size))),
                    _Owner(-2,bytearray(ctypes.string_at(output,output_size))),
                    _Owner(-3,bytearray(ctypes.string_at(workspace,workspace_size)))]
            machine=_Machine(cls.program,4_000_000,16<<20,None,128)
            status=machine.invoke(next(iter(machine.functions.values())),
                [_View(owners[0],False),_View(owners[1],True),_View(owners[2],True)])[0]
            if bytes(owners[0].data)!=ctypes.string_at(source,size):
                raise AssertionError('read-only packet changed')
            for pointer,owner in ((output,owners[1]),(workspace,owners[2])):
                ctypes.memmove(pointer,bytes(owner.data),len(owner.data))
            cls.observations.append(machine.resources())
            return status
        cls.entry=staticmethod(entry)

    def test_independent_VM_full_elf_and_input_order(self):
        for alignment in (16,32,64):
            expected=elf._reference_write_elf_object(CODE,SYMBOLS,RELOCATIONS,text_alignment=alignment)
            for symbols in itertools.permutations(SYMBOLS):
                wire,out,work=arena.packet(CODE,list(symbols),RELOCATIONS,text_alignment=alignment)
                status,before,after=raw_call(self.entry,wire,out,work)
                self.assertEqual(status,len(expected))
                self.assertEqual(after[0],before[0])
                self.assertEqual(after[1],before[1][:16]+expected+before[1][16+status:])
                self.assertEqual(after[2][:16],before[2][:16])
                self.assertEqual(after[2][-16:],before[2][-16:])
        self.assertTrue(all(x['live_owners']==x['live_local_loans']==0 for x in self.observations))

    def test_independent_VM_closed_frames_and_prewrite_refusal(self):
        rows,out,work=malformed_packets()
        for wire,refusal in rows:
            status,before,after=raw_call(self.entry,wire,out,work)
            self.assertEqual(status,refusal)
            self.assertEqual(after,before)
        wire,out,work=arena.packet(CODE,SYMBOLS,RELOCATIONS)
        expected=elf._reference_write_elf_object(CODE,SYMBOLS,RELOCATIONS)
        for output_size,workspace_size in ((len(expected)-1,work),(out,work-1),(0,0)):
            status,before,after=raw_call(self.entry,wire,output_size,workspace_size)
            self.assertEqual(status,arena.CAPACITY_REFUSAL)
            self.assertEqual(after[0],before[0]);self.assertEqual(after[1],before[1])
            self.assertEqual(after[2][:16],before[2][:16]);self.assertEqual(after[2][-16:],before[2][-16:])


AVAILABLE=(platform.system()=='Linux' and platform.machine()=='x86_64'
           and shutil.which('ld') and shutil.which('readelf'))


@unittest.skipUnless(AVAILABLE,'Linux x86-64, GNU ld and readelf are required')
class ObjectArenaNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.build_hia_machine_object import build as build_object
        from tools.build_hia_object_arena import build as build_arena
        cold_name=os.environ.get('HEPTA_HIA_SOURCE_BUILD_COLD_REPORT')
        if not cold_name:
            raise AssertionError('matching original cold qualification required')
        evidence=os.environ.get('HEPTA_HIA_OBJECT_ARENA_FIXTURE_EVIDENCE')
        if evidence:
            cls.root=Path(evidence);cls.root.mkdir(mode=0o700,parents=True,exist_ok=False)
        else:
            temp=tempfile.TemporaryDirectory(prefix='hia-native-object-arena-')
            cls.addClassCleanup(temp.cleanup);cls.root=Path(temp.name)
        cold=Path(cold_name);outer=json.loads(cold.read_bytes())
        nested=json.loads(Path(outer['nested_report']).read_bytes())
        compiler=Path(nested['generations'][-1]['produced_image'])
        cls.object_manifest=build_object(cls.root/'object',compiler,cold)
        cls.arena_manifest=build_arena(cls.root/'arena',compiler,cold)
        cls.arena_pin=sha256(cls.arena_manifest.read_bytes()).hexdigest()
        cls.image=arena.installed_object_arena(cls.arena_manifest,cls.arena_pin)

    def setUp(self):
        self.image=arena.installed_object_arena(self.arena_manifest,self.arena_pin)

    def test_full_reference_bytes_sorted_symbols_relocations_and_three_alignments(self):
        code=CODE+CODE
        symbols=SYMBOLS+[dict(name='z_export',offset=12,size=6,**{'global':True}),
                         dict(name='a_local',offset=18,size=6,**{'global':False})]
        relocations=RELOCATIONS+[dict(offset=13,symbol='external',type=4,addend=-4)]
        for alignment in (16,32,64):
            expected=elf._reference_write_elf_object(code,symbols,relocations,text_alignment=alignment)
            for order in itertools.permutations(symbols):
                for rels in (relocations,list(reversed(relocations))):
                    self.assertEqual(self.image.emit(code,list(order),rels,text_alignment=alignment),expected)

    def test_original_rejections_never_become_accepted_objects(self):
        for code,symbols,relocations in invalid_descriptions():
            with self.subTest(symbols=symbols,relocations=relocations):
                with self.assertRaises(elf.MachineObjectError) as expected:
                    elf._reference_write_elf_object(code,symbols,relocations)
                with self.assertRaises(elf.MachineObjectError) as actual:
                    self.image.emit(code,symbols,relocations)
                self.assertEqual(str(actual.exception),str(expected.exception))

    def test_original_string_subclass_record_keys_keep_full_native_ELF_bytes(self):
        class Key(str):
            pass
        symbols=[{Key(key):value for key,value in row.items()} for row in SYMBOLS]
        relocations=[{Key(key):value for key,value in row.items()} for row in RELOCATIONS]
        expected=elf._reference_write_elf_object(CODE,SYMBOLS,RELOCATIONS)
        actual_entry=self.image._entry
        entries=[]
        def observed(source,size,*arguments):
            status=actual_entry(source,size,*arguments)
            entries.append({'packet_sha256':sha256(ctypes.string_at(source,size)).hexdigest(),
                            'status':status,'image_sha256':self.image.image_sha256})
            return status
        with patch.object(self.image,'_entry',observed):
            for definitions,relocs in ((symbols,RELOCATIONS),(SYMBOLS,relocations),
                                       (symbols,relocations)):
                self.assertEqual(elf._reference_write_elf_object(CODE,definitions,relocs),expected)
                self.assertEqual(self.image.emit(CODE,definitions,relocs),expected)
        self.assertEqual(len(entries),3)
        self.assertEqual({row['status'] for row in entries},{len(expected)})
        self.assertEqual({row['packet_sha256'] for row in entries},
                         {sha256(arena.packet(CODE,SYMBOLS,RELOCATIONS)[0]).hexdigest()})
        self.assertEqual({row['image_sha256'] for row in entries},{self.image.image_sha256})

    def test_raw_refusals_and_private_arena_canaries(self):
        rows,out,work=malformed_packets()
        for wire,refusal in rows:
            status,before,after=raw_call(self.image._entry,wire,out,work)
            self.assertEqual(status,refusal);self.assertEqual(after,before)
        wire,out,work=arena.packet(CODE,SYMBOLS,RELOCATIONS)
        expected=elf._reference_write_elf_object(CODE,SYMBOLS,RELOCATIONS)
        for output_size,workspace_size in ((len(expected)-1,work),(out,work-1),(0,0)):
            status,before,after=raw_call(self.image._entry,wire,output_size,workspace_size)
            self.assertEqual(status,arena.CAPACITY_REFUSAL)
            self.assertEqual(after[0],before[0]);self.assertEqual(after[1],before[1])
            self.assertEqual(after[2][:16],before[2][:16]);self.assertEqual(after[2][-16:],before[2][-16:])

    def test_selected_writer_has_actual_native_entry_and_no_generic_primitive_roundtrip(self):
        import struct
        from hepta.hia_core_lowering_native import LoweringSession
        from hepta.hia_machine_object_selection import native_implementation_identity
        expected=elf._reference_write_elf_object(CODE,SYMBOLS,RELOCATIONS)
        with arena.native_object_arena_scope(self.object_manifest,self.arena_manifest,
                self.arena_pin,vars(elf)) as owner:
            identity=native_implementation_identity(vars(elf))
            calls=[];entry=owner._arena_image._entry
            def observed(source,size,*args):
                wire=ctypes.string_at(source,size)
                status=entry(source,size,*args)
                calls.append({'input_sha256':sha256(wire).hexdigest(),'status':status,
                    'image_sha256':owner._arena_image.image_sha256})
                return status
            with patch.object(owner._arena_image,'_entry',observed), \
                 patch.object(elf,'_reference_write_elf_object',side_effect=AssertionError('retained writer entered')), \
                 patch.object(struct,'pack',side_effect=AssertionError('host pack entered')), \
                 patch.object(LoweringSession,'_primitive',side_effect=AssertionError('generic object primitive entered')):
                self.assertEqual(elf.write_elf_object(CODE,SYMBOLS,RELOCATIONS),expected)
            self.assertEqual(native_implementation_identity(vars(elf)),identity)
            self.assertEqual(len(calls),1)
            self.assertEqual(calls[0]['status'],len(expected))
            self.assertEqual(calls[0]['image_sha256'],self.image.image_sha256)
            (self.root/'selected-native-entry.original.json').write_text(json.dumps(calls,indent=2)+'\n')

    def test_admitted_mapping_and_source_identity_survive_cache_eviction(self):
        from hepta.hia_json_preflight_native import _load_manifest
        expected=elf._reference_write_elf_object(CODE,SYMBOLS,RELOCATIONS)
        with arena.native_object_arena_scope(self.object_manifest,self.arena_manifest,
                self.arena_pin,vars(elf)) as owner:
            identity=owner._native_object_arena_identity();image=owner._arena_image
            _load_manifest.cache_clear()
            self.assertIs(owner._arena_image,image)
            self.assertEqual(owner._native_object_arena_identity(),identity)
            self.assertEqual(owner.invoke('write_elf_object',(CODE,SYMBOLS,RELOCATIONS,16)),
                             expected)

    def test_manifest_and_changed_or_missing_source_refuse(self):
        with self.assertRaises(ValueError):
            arena.installed_object_arena(self.arena_manifest,'0'*64)
        with tempfile.TemporaryDirectory() as directory:
            source=Path(directory)/'object_arena.hepta'
            source.write_bytes(arena.SOURCE.read_bytes()+b'\n')
            with patch.object(arena,'SOURCE',source):
                with self.assertRaises(ValueError):
                    arena.installed_object_arena(self.arena_manifest,self.arena_pin)
            source.unlink()
            with patch.object(arena,'SOURCE',source):
                with self.assertRaises(FileNotFoundError):
                    arena.installed_object_arena(self.arena_manifest,self.arena_pin)

    def test_maximum_symbol_inventory_and_byte_budget(self):
        count=65534
        code=b'\xc3'*count
        symbols=[dict(name='f%05d'%index,offset=index,size=1,**{'global':bool(index&1)})
                 for index in range(count)]
        self.assertEqual(self.image.emit(code,list(reversed(symbols)),[]),
                         elf._reference_write_elf_object(code,symbols,[]))
        symbols.append(dict(name='too_many',offset=count,size=1,**{'global':True}))
        with self.assertRaisesRegex(elf.MachineObjectError,'symbol inventory'):
            self.image.emit(code+b'\xc3',symbols,[])
        with self.assertRaisesRegex(elf.MachineObjectError,'byte budget'):
            self.image.emit(b'\xc3'*arena.MAX_OBJECT_BYTES,
                [dict(name='entry',offset=0,size=1,**{'global':True})],[])

    def test_real_ld_readelf_and_internal_and_external_call_execution(self):
        root=self.root/'independent-linker';root.mkdir()
        external=(b'\x48\x83\xec\x08\xbf\xdb\xff\xff\xff\xe8\0\0\0\0'
                  b'\x48\x83\xc4\x08\xc3')
        cases=[('internal',CODE,SYMBOLS,RELOCATIONS,ctypes.c_uint64),
               ('external',external,[dict(name='answer',offset=0,size=len(external),**{'global':True})],
                [dict(offset=10,symbol='abs',type=4,addend=-4)],ctypes.c_int)]
        records=[]
        for label,code,symbols,relocations,ctype in cases:
            raw=self.image.emit(code,symbols,relocations)
            obj=root/(label+'.o');obj.write_bytes(raw)
            inspect=subprocess.run(['readelf','-W','-h','-S','-s','-r',str(obj)],capture_output=True,timeout=20)
            (root/(label+'.readelf.stdout')).write_bytes(inspect.stdout)
            (root/(label+'.readelf.stderr')).write_bytes(inspect.stderr)
            self.assertEqual(inspect.returncode,0,inspect.stderr)
            self.assertIn(b'.note.GNU-stack',inspect.stdout)
            self.assertIn(b'R_X86_64_PLT32',inspect.stdout)
            shared=root/(label+'.so')
            argv=['ld','-shared','-z','noexecstack',str(obj),'-o',str(shared)]
            if label=='external':argv.append('-lc')
            linked=subprocess.run(argv,capture_output=True,timeout=20)
            (root/(label+'.ld.stdout')).write_bytes(linked.stdout)
            (root/(label+'.ld.stderr')).write_bytes(linked.stderr)
            self.assertEqual(linked.returncode,0,linked.stderr)
            library=ctypes.CDLL(str(shared));library.answer.argtypes=[];library.answer.restype=ctype
            result=library.answer();self.assertEqual(result,37)
            records.append({'label':label,'object_sha256':sha256(raw).hexdigest(),
                'linked_sha256':sha256(shared.read_bytes()).hexdigest(),'argv':argv,'actual_result':result})
        (root/'actual-consumers.json').write_text(json.dumps(records,indent=2)+'\n')

    def test_concurrent_calls_keep_private_sorting_and_output_arenas(self):
        from concurrent.futures import ThreadPoolExecutor
        cases=[]
        for index in range(16):
            code=b'\xb8'+index.to_bytes(4,'little')+b'\xc3'
            symbols=[dict(name='f%d'%index,offset=0,size=len(code),**{'global':bool(index&1)})]
            cases.append((code,symbols,[]))
        expected=[elf._reference_write_elf_object(*case) for case in cases]
        with ThreadPoolExecutor(max_workers=4) as pool:
            actual=list(pool.map(lambda case:self.image.emit(*case),cases))
        self.assertEqual(actual,expected)

    def test_concurrent_sorted_records_hold_disjoint_live_buffer_extents(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        cases=[]
        for index in range(16):
            code=b''.join(b'\xe8\0\0\0\0\xc3\xb8'+
                          (index*3+part).to_bytes(4,'little')+b'\xc3' for part in range(3))
            definitions=[dict(name=label+'_%d'%index,offset=offset,size=6,
                              **{'global':public}) for label,offset,public in
                         (('z_export',0,True),('a_local',6,False),('m_export',12,True),
                          ('b_local',18,False),('u_export',24,True),('c_local',30,False))]
            relocs=[dict(offset=1,symbol='a_local_%d'%index,type=4,addend=-4),
                    dict(offset=13,symbol='external_%d'%index,type=4,addend=-4),
                    dict(offset=25,symbol='b_local_%d'%index,type=4,addend=-4)]
            shift=index%len(definitions)
            definitions=definitions[shift:]+definitions[:shift]
            if index&1:definitions.reverse()
            if index&2:relocs.reverse()
            cases.append((code,definitions,relocs))
        expected=[elf._reference_write_elf_object(*case) for case in cases]
        lock=threading.Lock()
        rendezvous=threading.Barrier(4)
        active={}
        records=[]
        maximum=[0]
        actual_entry=self.image._entry
        def observed(source,size,output,output_size,workspace,workspace_size):
            thread=threading.get_ident()
            source_address=ctypes.cast(source,ctypes.c_void_p).value
            ranges=[('input',source_address,source_address+size),
                    ('output_with_guards',output-16,output+output_size+16),
                    ('workspace_with_guards',workspace-16,workspace+workspace_size+16)]
            record={'thread':thread,'ranges':[{'role':role,'begin':begin,'end':end}
                                             for role,begin,end in ranges],
                    'packet_sha256':sha256(ctypes.string_at(source,size)).hexdigest(),
                    'image_sha256':self.image.image_sha256}
            with lock:
                self.assertNotIn(thread,active)
                all_ranges=ranges+[value for row in active.values() for value in row]
                for left,right in itertools.combinations(all_ranges,2):
                    self.assertTrue(left[2]<=right[1] or right[2]<=left[1],
                                    (left,right))
                active[thread]=ranges
                maximum[0]=max(maximum[0],len(active))
            try:
                rendezvous.wait(timeout=20)
                with lock:
                    record['simultaneous_live_calls']=len(active)
                    self.assertEqual(record['simultaneous_live_calls'],4)
                status=actual_entry(source,size,output,output_size,workspace,workspace_size)
                record['status']=status
                rendezvous.wait(timeout=20)
                return status
            finally:
                with lock:
                    del active[thread]
                    records.append(record)
        with patch.object(self.image,'_entry',observed):
            with ThreadPoolExecutor(max_workers=4) as pool:
                actual=list(pool.map(lambda case:self.image.emit(*case),cases))
        self.assertEqual(actual,expected)
        self.assertEqual(active,{})
        self.assertEqual(maximum[0],4)
        self.assertEqual(len(records),len(cases))
        expected_packets={sha256(arena.packet(*case)[0]).hexdigest():len(raw)
                          for case,raw in zip(cases,expected)}
        self.assertEqual(len(expected_packets),len(cases))
        self.assertEqual({row['packet_sha256'] for row in records},set(expected_packets))
        for record in records:
            self.assertEqual(record['simultaneous_live_calls'],4)
            self.assertEqual(record['status'],expected_packets[record['packet_sha256']])
            self.assertEqual(record['image_sha256'],self.image.image_sha256)
        (self.root/'concurrent-private-extents.original.json').write_text(
            json.dumps({'cases':len(cases),'maximum_simultaneous_live_calls':maximum[0],
                        'records':records,'all_ELF_bytes_equal_reference':True},
                       sort_keys=True,indent=2)+'\n')

    def test_sdist_wheel_installed_complete_writer_without_checkout(self):
        import sys
        from tools.hia_selfhost_contract import CONTRACT_PATH,file_digests
        case=self.root/'installed-arena';case.mkdir()
        source=case/'source';source.mkdir()
        for name in {*file_digests(),CONTRACT_PATH,'setup.py','pyproject.toml','MANIFEST.in'}:
            target=source/name;target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes((ROOT/name).read_bytes())
        processes=[]
        def run(label,argv,cwd,env=None):
            result=subprocess.run(argv,cwd=cwd,env=env,capture_output=True,timeout=60)
            (case/(label+'.stdout')).write_bytes(result.stdout)
            (case/(label+'.stderr')).write_bytes(result.stderr)
            processes.append({'label':label,'argv':argv,'cwd':str(cwd),
                'returncode':result.returncode,'stdout_sha256':sha256(result.stdout).hexdigest(),
                'stderr_sha256':sha256(result.stderr).hexdigest()})
            (case/'processes.original.json').write_text(json.dumps(processes,indent=2)+'\n')
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            return result
        run('sdist',[sys.executable,'-B','setup.py','sdist','--dist-dir',str(case/'sdist')],source)
        archive,=(case/'sdist').glob('*.tar.gz')
        run('wheel',[sys.executable,'-B','-m','pip','wheel','--no-cache-dir','--no-deps',
            '--no-index','--no-build-isolation','--wheel-dir',str(case/'wheels'),str(archive)],case)
        wheel,=(case/'wheels').glob('*.whl')
        installed=case/'installed'
        run('install',[sys.executable,'-B','-m','pip','install','--no-cache-dir','--no-deps',
            '--no-index','--target',str(installed),str(wheel)],case)
        expected={'python':{p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest()
                           for p in sorted((ROOT/'hepta').rglob('*.py')) if '_data' not in p.parts},
            'arena_source_sha256':sha256(arena.SOURCE.read_bytes()).hexdigest(),
            'arena_image_sha256':self.image.image_sha256,'code_hex':CODE.hex(),
            'symbols':SYMBOLS,'relocations':RELOCATIONS,
            'elf_hex':elf._reference_write_elf_object(CODE,SYMBOLS,RELOCATIONS).hex()}
        request=case/'expected.json';request.write_text(json.dumps(expected,sort_keys=True))
        script=case/'installed-child.py';script.write_text(INSTALLED_ARENA_CHILD)
        env={key:value for key,value in os.environ.items()
             if not key.startswith('HEPTA_HIA_') and key!='PYTHONPATH'}
        env['PATH']=''
        result=run('installed-execution',[sys.executable,'-I','-S','-B',str(script),str(installed),
            str(self.object_manifest),str(self.arena_manifest),self.arena_pin,str(request)],case,env)
        observed=json.loads(result.stdout)
        self.assertEqual(observed['status'],'INSTALLED_NATIVE_OBJECT_ARENA_PASS')
        self.assertEqual(observed['native_entry_calls'],1)
        self.assertEqual(observed['generic_primitive_calls'],0)
        self.assertEqual(observed['arena_image_sha256'],self.image.image_sha256)
        self.assertEqual(observed['elf_sha256'],sha256(bytes.fromhex(expected['elf_hex'])).hexdigest())
        self.assertEqual(observed['refused'],['bad-pin','changed-installed-source','missing-installed-source'])
        for name in ('installed_modules_only','isolated_without_site_and_empty_PATH',
                     'authoring_and_subprocess_forbidden','retained_writer_and_host_pack_forbidden',
                     'eighteen_generic_primitives_remain_hosted_elsewhere'):
            self.assertIs(observed[name],True)
        (case/'report.original.json').write_text(json.dumps(observed,sort_keys=True,indent=2)+'\n')


INSTALLED_ARENA_CHILD = r'''
import ctypes
from contextlib import ExitStack
from hashlib import sha256
import importlib.abc
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
from unittest.mock import patch

installed,object_manifest,arena_manifest,pin,request=sys.argv[1:]
installed=Path(installed).resolve(strict=True)
sys.path.insert(0,str(installed))
class NoCheckout(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname in ('tools','tests') or fullname.startswith(('tools.','tests.')):
            raise AssertionError('installed arena imported checkout code: '+fullname)
sys.meta_path.insert(0,NoCheckout())
expected=json.loads(Path(request).read_bytes())
for name,digest in expected['python'].items():
    assert sha256((installed/name).read_bytes()).hexdigest()==digest
actual_python={p.relative_to(installed).as_posix()
               for p in (installed/'hepta').rglob('*.py') if '_data' not in p.parts}
assert actual_python==set(expected['python'])
from hepta import hia_object_arena_native as arena,hia_machine_elf as elf
from hepta.hia_core_lowering_native import LoweringSession
from hepta.hia_machine_object_selection import native_implementation_identity
source=arena.SOURCE.resolve(strict=True)
assert source.is_relative_to(installed/'hepta'/'_data')
assert sha256(source.read_bytes()).hexdigest()==expected['arena_source_sha256']
calls=[];primitives=[];refused=[]
def forbidden(*args,**kwargs):
    raise AssertionError('installed arena used an authoring child, host pack or retained writer')
def primitive(*args,**kwargs):
    primitives.append('attempt')
    raise AssertionError('selected complete arena entered a generic object primitive')
with ExitStack() as outer:
    outer.enter_context(patch.object(subprocess,'Popen',side_effect=forbidden))
    outer.enter_context(patch.object(subprocess,'run',side_effect=forbidden))
    with arena.native_object_arena_scope(object_manifest,arena_manifest,pin,vars(elf)) as owner:
        image=owner._arena_image;identity=native_implementation_identity(vars(elf))
        assert image.image_sha256==expected['arena_image_sha256']
        original_entry=image._entry
        def entry(source_pointer,length,*arguments):
            wire=ctypes.string_at(source_pointer,length)
            status=original_entry(source_pointer,length,*arguments)
            calls.append({'packet_sha256':sha256(wire).hexdigest(),'status':status})
            return status
        with ExitStack() as guards:
            guards.enter_context(patch.object(image,'_entry',entry))
            guards.enter_context(patch.object(struct,'pack',side_effect=forbidden))
            guards.enter_context(patch.object(LoweringSession,'_primitive',primitive))
            for name in ('_reference_name','_reference_exact_int','_reference_write_elf_object'):
                guards.enter_context(patch.object(elf,name,side_effect=forbidden))
            actual=elf.write_elf_object(bytes.fromhex(expected['code_hex']),
                                       expected['symbols'],expected['relocations'])
            assert actual==bytes.fromhex(expected['elf_hex'])
        assert native_implementation_identity(vars(elf))==identity
    assert not primitives and len(calls)==1 and calls[0]['status']==len(actual)
    try:
        arena.installed_object_arena(arena_manifest,'0'*64)
    except ValueError:
        refused.append('bad-pin')
    else:
        raise AssertionError('incorrect installed manifest pin was accepted')
    original=source.read_bytes()
    try:
        source.write_bytes(original+b'\n')
        try:
            arena.installed_object_arena(arena_manifest,pin)
        except ValueError:
            refused.append('changed-installed-source')
        else:
            raise AssertionError('changed installed HIA source was accepted')
        source.write_bytes(original);source.unlink()
        try:
            arena.installed_object_arena(arena_manifest,pin)
        except FileNotFoundError:
            refused.append('missing-installed-source')
        else:
            raise AssertionError('missing installed HIA source fell back to checkout')
    finally:
        source.write_bytes(original)
    assert arena.installed_object_arena(arena_manifest,pin).image_sha256==image.image_sha256
for name,module in tuple(sys.modules.items()):
    if name=='hepta' or name.startswith('hepta.'):
        assert Path(module.__file__).resolve().is_relative_to(installed),(name,module.__file__)
assert not any(n in ('tools','tests') or n.startswith(('tools.','tests.')) for n in sys.modules)
assert sys.flags.isolated and sys.flags.no_site and os.environ['PATH']==''
print(json.dumps({'status':'INSTALLED_NATIVE_OBJECT_ARENA_PASS',
    'native_entry_calls':len(calls),'native_entry_observations':calls,
    'generic_primitive_calls':len(primitives),'arena_image_sha256':image.image_sha256,
    'arena_source_sha256':sha256(source.read_bytes()).hexdigest(),'elf_sha256':sha256(actual).hexdigest(),
    'refused':refused,'installed_modules_only':True,'isolated_without_site_and_empty_PATH':True,
    'authoring_and_subprocess_forbidden':True,'retained_writer_and_host_pack_forbidden':True,
    'eighteen_generic_primitives_remain_hosted_elsewhere':True},sort_keys=True))
'''
