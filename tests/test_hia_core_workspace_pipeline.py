"""The current workspace JSON image must reach native semantic compilation."""
import copy
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import shutil
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from tools.generate_hia_core_workspace_pipeline import MAGIC,BUNDLE_LIMIT,template,document
from hepta.hia_agent_assembly import assemble_program,render_assembly
from tests.test_hia_core_module_graph_native import project
from tests.test_hia_program import b,c,f,i,ret

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'examples/hia_bootstrap/core_workspace_pipeline_packer.hepta'


def frame(workspace,admission,frontend,compiler,profile=1):
    return struct.pack('<6Q',MAGIC,len(workspace),len(admission),len(frontend),len(compiler),profile)+workspace+admission+frontend+compiler


def expected_image(workspace,admission,frontend,compiler):
    prefix,holes=template();data=bytearray(prefix+workspace+admission+frontend+compiler)
    struct.pack_into('<QQ',data,96,len(data),len(data))
    for name,start in [('workspace',len(prefix)),('admission',len(prefix)+len(workspace)),
                       ('frontend',len(prefix)+len(workspace)+len(admission)),
                       ('compiler',len(prefix)+len(workspace)+len(admission)+len(frontend))]:
        struct.pack_into('<i',data,holes[name],start-holes[name]-4)
    return bytes(data)


def vm_pack(wire,capacity):
    from hepta.hia_program_runtime import _Machine,_Owner,_View
    checked=assemble_program(SOURCE.read_bytes());machine=_Machine(checked,2000000,16<<20,None,256)
    owners=[_Owner(-1,bytearray(wire)),_Owner(-2,bytearray(b'\xa5'*capacity)),_Owner(-3,bytearray())]
    entry=next(fn for fn in checked.as_dict()['functions'] if fn['name']=='f0')
    status=machine.invoke(entry,[_View(owners[0],False),_View(owners[1],True),_View(owners[2],True)])[0]
    return status,bytes(owners[1].data[:status]) if status<=capacity else bytes(owners[1].data)


def observe_v9_loaded_object(test, case, obj, expected):
    """Scoped diagnostic loader for the known v9 regression object, not a public loader."""
    import sys
    from tools.hia_selfhost_process_owner import run_owned
    case = Path(case)
    case.mkdir(exist_ok=True)
    # A caller may have retained this exact object already. Never reinterpret
    # or substitute a different path's contents.
    object_path = case / 'object.o'
    if object_path.exists():
        test.assertEqual(object_path.read_bytes(), obj)
    else:
        object_path.write_bytes(obj)
    library = case / 'object.so'
    subprocess.run(['ld', '-m', 'elf_x86_64', '-shared', '-z', 'defs', '-z',
                    'noexecstack', str(case / 'object.o'), '-o', str(library), '-lc'],
                   check=True, capture_output=True, timeout=20)
    final = library.read_bytes()
    # In an owned fresh child, bind the actual dlsym address and all
    # executable bytes to the original sealed file before and after
    # invoking the exact generated probe. No Safe Core proof is
    # claimed for this allocator/loan/word-memory development scope.
    child = """
import ctypes, hashlib, json, os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols, NativeMappingRejected
from hepta.hia_safe_core_elf import _ELF
from hepta.hia_safe_core_loaded import _executable_ranges
raw = Path(sys.argv[2]).read_bytes()
assert hashlib.sha256(raw).hexdigest() == sys.argv[3]
fd, seals = _sealed_executable(raw)
try:
    owner = ctypes.CDLL('/proc/self/fd/' + str(fd))
    probe = owner.probe
    probe.argtypes, probe.restype = [], ctypes.c_uint64
    elf = _ELF(raw, 3)
    symbol, = [row for row in elf.symbols('.dynsym') if row['name'] == 'probe']
    address = ctypes.cast(probe, ctypes.c_void_p).value
    bias = address - symbol['value']
    segments = [s for s in elf.segments if s['type'] == 1 and s['flags'] & 1]
    assert segments
    def observe():
        mapping = verify_loaded_symbols(fd, {'probe':probe})
        assert os.pread(fd, len(raw)+1, 0) == raw
        segment, = [s for s in segments if s['addr'] <= symbol['value'] < s['addr']+s['filesz']]
        assert mapping['symbols']['probe']['file_offset'] == segment['offset']+symbol['value']-segment['addr']
        out = []
        mem = os.open('/proc/self/mem', os.O_RDONLY | os.O_CLOEXEC)
        try:
            for s in segments:
                assert s['flags'] == 5 and 0 < s['filesz'] <= 1 << 20
                start = bias+s['addr']
                ranges = _executable_ranges(start,s['filesz'],s['offset'],mapping)
                loaded = os.pread(mem,s['filesz'],start)
                assert len(loaded)==s['filesz'] and loaded==raw[s['offset']:s['offset']+s['filesz']]
                out.append({'bytes':len(loaded),'sha256':hashlib.sha256(loaded).hexdigest(),'ranges':ranges})
        finally:
            os.close(mem)
        return mapping,out
    before = observe()
    wrong_fd,_ = _sealed_executable(raw)
    try:
        try:
            verify_loaded_symbols(wrong_fd, {'probe':probe})
        except NativeMappingRejected:
            pass
        else:
            raise AssertionError('different sealed inode accepted')
    finally:
        os.close(wrong_fd)
    result = probe()
    assert observe() == before
    print(json.dumps({'result':result,'mapping':before[0],'rx':before[1],
                      'different_sealed_inode_refused':True},sort_keys=True))
finally:
    os.close(fd)
"""
    owner = run_owned([sys.executable, '-I', '-B', '-c', child, str(ROOT),
                       str(library), sha256(final).hexdigest()],
                      cwd=case, env={'PATH':'','LC_ALL':'C.UTF-8'},
                      stdout_path=case/'execution.stdout',
                      stderr_path=case/'execution.stderr',
                      receipt_path=case/'execution-owner.json',
                      qualification_seconds=20, cleanup_seconds=3)
    test.assertEqual(owner['status'], 'OWNED_PROCESS_COMPLETED')
    test.assertEqual(owner['returncode'], 0, (case/'execution.stderr').read_text())
    test.assertTrue(owner['cleanup']['complete'])
    loaded = json.loads((case/'execution.stdout').read_bytes())
    test.assertEqual(loaded['result'], expected)
    test.assertTrue(loaded['different_sealed_inode_refused'])
    test.assertTrue(loaded['rx'])
    return {'final_sha256':sha256(final).hexdigest(), 'loaded':loaded,
            'execution_owner':owner, 'diagnostic_external_linker':'ld'}


class CoreWorkspacePipelineSourceTests(unittest.TestCase):
    @staticmethod
    def _custody_fixture(folder, *, large=False):
        """Synthetic code is data only: every test substitutes the process edge."""
        from tools.build_hia_core_workspace_pipeline import SCHEMA,SOURCES,PROFILE
        from hepta.hia_machine_elf import _reference_write_elf_object
        root=Path(folder).resolve();parent=root/'out';parent.mkdir(mode=0o700)
        code=bytearray((1<<20)+64 if large else 64)
        code[:7]=b'\x7fELF\x02\x01\x01';struct.pack_into('<HH',code,16,2,62);code=bytes(code)
        executable=root/'hia-workspace-compile';executable.write_bytes(code);executable.chmod(0o600)
        sources={name:sha256(name.encode()).hexdigest() for name in SOURCES}
        metadata={'schema':SCHEMA,'status':'NATIVE_WORKSPACE_PIPELINE_BUILT','profile':PROFILE,
            'mandatory_complete_primitive_Core_admission':True,'source_manifest':sources,
            'source_sha256':sources,'executable_path':executable.name,'executable_sha256':sha256(code).hexdigest()}
        if large:metadata['source-test-padding']='x'*16384
        manifest=root/'build.json';manifest.write_text(json.dumps(metadata));manifest.chmod(0o600)
        obj=_reference_write_elf_object(b'\xc3',[{'name':'custody_data','offset':0,'size':1,'global':True}],[])
        return root,manifest,executable,parent/'result',code,obj,sources

    def test_pipeline_data_only_sealed_capture_deadline_and_two_complete_outputs(self):
        import fcntl,time
        from tools.compile_hia_core_workspace import compile_pipeline
        from hepta import hia_program_selfhost as custody
        with tempfile.TemporaryDirectory(prefix='hia-pipeline-custody-') as temporary:
            root,manifest,executable,output,code,obj,sources=self._custody_fixture(temporary,large=True)
            now=[100.0];opened=[]
            def source_read():
                now[0]=max(now[0],102.0)
                return dict(sources)
            def data_only(fd,wire,timeout,cwd,*,deadline):
                opened.append(fd);self.assertEqual(os.pread(fd,len(code)+1,0),code)
                self.assertEqual(fcntl.fcntl(fd,1034)&15,15)
                self.assertEqual((wire,timeout,deadline),(b'{}',18.0,120.0))
                self.assertTrue(Path(cwd).is_dir());now[0]=104.0
                return obj,{'returncode':0}
            with patch('tools.build_hia_core_workspace_pipeline.current_sources',side_effect=source_read) as current, \
                    patch.object(custody,'_run',side_effect=data_only) as run, \
                    patch.object(time,'monotonic',side_effect=lambda:now[0]), \
                    patch.dict(os.environ,{'HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST':''}):
                image=compile_pipeline(b'{}',manifest,output)
            self.assertEqual(run.call_count,1);self.assertEqual(current.call_count,3)
            self.assertEqual(image,output/'core.o');self.assertEqual(image.read_bytes(),obj)
            self.assertEqual({p.name for p in output.iterdir()},{'core.o','workspace.receipt.json'})
            expected={'schema':'hepta.hia.core-workspace-pipeline-compilation.v1','status':'NATIVE_LINKED_CORE_COMPILED',
                'workspace_sha256':sha256(b'{}').hexdigest(),'output_sha256':sha256(obj).hexdigest(),
                'manifest_sha256':sha256(manifest.read_bytes()).hexdigest(),'executable_sha256':sha256(code).hexdigest(),
                'host_payload_decoder_materializer_renderer_and_semantic_checker':False,
                'mandatory_native_semantic_compiler':True,'sealed_code_descriptor':True,
                'mandatory_complete_primitive_Core_admission':True,
                'host_filesystem_build_install_custody':True,'whole_native_delivery_qualified':False,'production_activated':False}
            self.assertEqual((output/'workspace.receipt.json').read_bytes(),
                             (json.dumps(expected,indent=2,sort_keys=True)+'\n').encode())
            self.assertEqual(output.stat().st_mode&0o777,0o700)
            for path in output.iterdir():
                self.assertEqual(path.stat().st_nlink,1);self.assertEqual(path.stat().st_mode&0o777,0o600)
            self.assertFalse(list(output.parent.glob('.hia-workspace-*')))
            with self.assertRaises(OSError):os.fstat(opened[0])
            self.assertGreater(len(code),custody.MAX_EXECUTABLE_BYTES)
            self.assertGreater(manifest.stat().st_size,custody.MAX_MANIFEST_BYTES)
            self.assertEqual((custody.MAX_MANIFEST_BYTES,custody.MAX_EXECUTABLE_BYTES),(16384,1<<20))

    def test_pipeline_bounded_files_and_publication_selection_refuse_before_process(self):
        from tools.compile_hia_core_workspace import compile_pipeline
        from hepta import hia_program_selfhost as custody
        for case in ('large-manifest','large-image','manifest-link','image-hardlink','writable-image','publication'):
            with self.subTest(case=case), tempfile.TemporaryDirectory(prefix='hia-pipeline-input-') as temporary:
                root,manifest,executable,output,code,obj,sources=self._custody_fixture(temporary)
                selected=''
                if case=='large-manifest':
                    with manifest.open('wb') as stream:stream.truncate((1<<20)+1)
                elif case=='large-image':
                    with executable.open('wb') as stream:stream.truncate(BUNDLE_LIMIT+1)
                elif case=='manifest-link':
                    alias=root/'alias.json';alias.symlink_to(manifest);manifest=alias
                elif case=='image-hardlink':os.link(executable,root/'another-link')
                elif case=='writable-image':executable.chmod(0o622)
                else:selected=str(root/'unadmitted-publication.json')
                with patch('tools.build_hia_core_workspace_pipeline.current_sources',return_value=sources), \
                        patch.object(custody,'_run') as run,patch.object(custody,'_sealed_executable') as seal, \
                        patch.dict(os.environ,{'HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST':selected}):
                    with self.assertRaises((ValueError,OSError)):
                        compile_pipeline(b'{}',manifest,output)
                run.assert_not_called();seal.assert_not_called();self.assertFalse(output.exists())

    def test_pipeline_original_deadline_and_fresh_input_checks_refuse_before_publication(self):
        import time
        from tools.compile_hia_core_workspace import compile_pipeline
        from hepta import hia_program_selfhost as custody
        for case in ('preparation-late','child-late','image-changed','manifest-changed','sources-changed'):
            with self.subTest(case=case), tempfile.TemporaryDirectory(prefix='hia-pipeline-late-') as temporary:
                root,manifest,executable,output,code,obj,sources=self._custody_fixture(temporary)
                now=[100.0];calls=[0]
                def current():
                    calls[0]+=1
                    if case=='preparation-late':now[0]=120.0
                    return {} if case=='sources-changed' and calls[0]>1 else dict(sources)
                def data_only(*args,**kwargs):
                    if case=='child-late':now[0]=120.0
                    if case=='image-changed':executable.write_bytes(code+b'x')
                    if case=='manifest-changed':manifest.write_bytes(manifest.read_bytes()+b' ')
                    return obj,{'returncode':0}
                with patch('tools.build_hia_core_workspace_pipeline.current_sources',side_effect=current), \
                        patch.object(custody,'_run',side_effect=data_only) as run, \
                        patch.object(time,'monotonic',side_effect=lambda:now[0]), \
                        patch.dict(os.environ,{'HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST':''}):
                    with self.assertRaises(ValueError) as caught:compile_pipeline(b'{}',manifest,output)
                if case.endswith('late'):self.assertEqual(caught.exception.code,'E_HIA_SELFHOST_TIMEOUT')
                self.assertEqual(run.call_count,0 if case=='preparation-late' else 1)
                self.assertFalse(output.exists());self.assertFalse(list(output.parent.glob('.hia-workspace-*')))

    def test_pipeline_status_translation_preserves_timeout_and_limit_first_causes(self):
        from tools.compile_hia_core_workspace import compile_pipeline
        from hepta.hia_core_module_graph_native import CoreModuleRejected
        from hepta import hia_program_selfhost as custody
        cases=(('E_HIA_SELFHOST_COMPILE',2,CoreModuleRejected),
               ('E_HIA_SELFHOST_COMPILE',3,OverflowError),('E_HIA_SELFHOST_COMPILE',1,OSError),
               ('E_HIA_SELFHOST_COMPILE',0,OSError),('E_HIA_SELFHOST_TIMEOUT',2,custody.SelfhostBuildRejected),
               ('E_HIA_SELFHOST_OUTPUT_LIMIT',3,custody.SelfhostBuildRejected))
        for code,status,kind in cases:
            with self.subTest(code=code,status=status),tempfile.TemporaryDirectory(prefix='hia-pipeline-status-') as temporary:
                root,manifest,executable,output,image,obj,sources=self._custody_fixture(temporary)
                error=custody.SelfhostBuildRejected(code,'controlled refusal');error.capture={'returncode':status}
                opened=[]
                def refusal(fd,*args,**kwargs):opened.append(fd);raise error
                with patch('tools.build_hia_core_workspace_pipeline.current_sources',return_value=sources), \
                        patch.object(custody,'_run',side_effect=refusal), \
                        patch.dict(os.environ,{'HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST':''}):
                    with self.assertRaises(kind) as caught:compile_pipeline(b'{}',manifest,output)
                if code!='E_HIA_SELFHOST_COMPILE':self.assertIs(caught.exception,error)
                else:self.assertIs(caught.exception.__cause__,error)
                self.assertFalse(output.exists())
                with self.assertRaises(OSError):os.fstat(opened[0])

    def test_pipeline_incomplete_seals_close_real_descriptor_before_actual_run_edge(self):
        import fcntl
        from tools.compile_hia_core_workspace import compile_pipeline
        from hepta import hia_program_selfhost as custody
        actual_fcntl=fcntl.fcntl;actual_create=os.memfd_create
        for observed in (7,True,15.0):
            with self.subTest(observed=observed),tempfile.TemporaryDirectory(prefix='hia-pipeline-seal-') as temporary:
                root,manifest,executable,output,code,obj,sources=self._custody_fixture(temporary)
                opened=[]
                def create(*args,**kwargs):
                    descriptor=actual_create(*args,**kwargs);opened.append(descriptor);return descriptor
                def readback(fd,command,*args):
                    return observed if command==1034 else actual_fcntl(fd,command,*args)
                with patch('tools.build_hia_core_workspace_pipeline.current_sources',return_value=sources), \
                        patch.object(os,'memfd_create',side_effect=create),patch.object(fcntl,'fcntl',side_effect=readback), \
                        patch.object(custody,'_run') as run, \
                        patch.dict(os.environ,{'HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST':''}):
                    with self.assertRaisesRegex(OSError,'complete kernel seals'):compile_pipeline(b'{}',manifest,output)
                run.assert_not_called();self.assertFalse(output.exists());self.assertEqual(len(opened),1)
                with self.assertRaises(OSError):os.fstat(opened[0])

    def test_pipeline_publication_failure_late_result_and_parent_substitution(self):
        import time
        from tools.compile_hia_core_workspace import compile_pipeline
        from hepta import hia_program_selfhost as custody,artifact_publication as publication
        real_publish=publication.publish_verified;real_verify=publication.verify_published
        real_close=custody._OutputDirectory.close
        for case in ('second-link','late-readback','foreign-replacement','parent-replacement',
                     'publication-selected-late','final-close-error','final-close-late'):
            with self.subTest(case=case),tempfile.TemporaryDirectory(prefix='hia-pipeline-publication-') as temporary:
                root,manifest,executable,output,code,obj,sources=self._custody_fixture(temporary)
                now=[100.0];closed=[False];original=OSError('controlled publication or final-close failure')
                def data_only(*args,**kwargs):
                    if case=='parent-replacement':
                        output.parent.rename(root/'original-parent');output.parent.mkdir(mode=0o700)
                        (output.parent/'foreign').write_bytes(b'preserve')
                    return obj,{'returncode':0}
                def publish(stage,destination,raw):
                    if destination.name=='workspace.receipt.json' and case in ('second-link','foreign-replacement'):
                        if case=='foreign-replacement':
                            (output/'core.o').unlink();(output/'core.o').write_bytes(b'foreign replacement')
                        raise original
                    result=real_publish(stage,destination,raw)
                    if case=='publication-selected-late':
                        os.environ['HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST']=str(root/'unselected-owner')
                    return result
                def close(directory):
                    real_close(directory)
                    if directory.path==output.parent and not closed[0]:
                        closed[0]=True
                        if case=='final-close-error':raise original
                        if case=='final-close-late':now[0]=120.0
                def verify(stage,destination,raw):
                    result=real_verify(stage,destination,raw)
                    if case=='late-readback' and destination.name=='workspace.receipt.json':now[0]=120.0
                    return result
                with patch('tools.build_hia_core_workspace_pipeline.current_sources',return_value=sources), \
                        patch.object(custody,'_run',side_effect=data_only), \
                        patch.object(publication,'publish_verified',side_effect=publish), \
                        patch.object(publication,'verify_published',side_effect=verify), \
                        patch.object(custody._OutputDirectory,'close',new=close), \
                        patch.object(time,'monotonic',side_effect=lambda:now[0]), \
                        patch.dict(os.environ,{'HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST':''}):
                    with self.assertRaises((ValueError,OSError)) as caught:compile_pipeline(b'{}',manifest,output)
                if case in ('second-link','foreign-replacement','final-close-error'):
                    self.assertIs(caught.exception,original)
                if case in ('late-readback','final-close-late'):
                    self.assertEqual(caught.exception.code,'E_HIA_SELFHOST_TIMEOUT')
                if case=='foreign-replacement':
                    self.assertEqual((output/'core.o').read_bytes(),b'foreign replacement')
                    self.assertFalse((output/'workspace.receipt.json').exists())
                else:self.assertFalse(output.exists())
                if case=='parent-replacement':self.assertEqual((output.parent/'foreign').read_bytes(),b'preserve')
                self.assertFalse(list(root.glob('*/.hia-workspace-*')))

    def test_pipeline_cli_keeps_manifest_and_output_aliases_for_no_follow_refusal(self):
        import runpy,sys
        from hepta import hia_program_selfhost as custody
        for case in ('manifest','output'):
            with self.subTest(case=case),tempfile.TemporaryDirectory(prefix='hia-pipeline-cli-') as temporary:
                root,manifest,executable,output,code,obj,sources=self._custody_fixture(temporary)
                source=root/'input.json';source.write_bytes(b'{}')
                if case=='manifest':
                    alias=root/'manifest-alias';alias.symlink_to(manifest);manifest=alias
                else:
                    alias=root/'output-alias';alias.symlink_to(output.parent,target_is_directory=True);output=alias/'result'
                argv=[str(ROOT/'tools/compile_hia_core_workspace.py'),'--source',str(source),
                      '--output',str(output),'--pipeline-manifest',str(manifest)]
                with patch('tools.build_hia_core_workspace_pipeline.current_sources',return_value=sources), \
                        patch.object(custody,'_run') as run,patch.object(sys,'argv',argv), \
                        patch.dict(os.environ,{'HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST':''}):
                    with self.assertRaises(OSError):runpy.run_path(argv[0],run_name='__main__')
                run.assert_not_called();self.assertFalse(output.exists())

    def test_actual_kernel_code_seals_without_named_fcntl_constants(self):
        import fcntl
        from tools.compile_hia_core_workspace import _seal_code_descriptor
        absent={'F_ADD_SEALS','F_GET_SEALS','F_SEAL_WRITE','F_SEAL_GROW','F_SEAL_SHRINK','F_SEAL_SEAL'}
        descriptor=os.memfd_create('hia-workspace-seal-control',os.MFD_ALLOW_SEALING)
        try:
            os.write(descriptor,b'actual kernel seal control')
            remaining={name:value for name,value in vars(fcntl).items() if name not in absent}
            with patch.dict(fcntl.__dict__,remaining,clear=True):
                _seal_code_descriptor(descriptor)
            self.assertEqual(fcntl.fcntl(descriptor,1034)&15,15)
            with self.assertRaises(PermissionError):os.write(descriptor,b'forbidden')
        finally:os.close(descriptor)

    def test_incomplete_or_untyped_kernel_seal_readback_refuses(self):
        import fcntl
        from tools.compile_hia_core_workspace import _seal_code_descriptor
        actual=fcntl.fcntl
        for observed in (0,7,True,15.0):
            with self.subTest(observed=observed):
                descriptor=os.memfd_create('hia-workspace-seal-refusal',os.MFD_ALLOW_SEALING)
                try:
                    os.write(descriptor,b'actual kernel seal control')
                    def readback(fd,command,*arguments):
                        return observed if command==1034 else actual(fd,command,*arguments)
                    with patch.object(fcntl,'fcntl',side_effect=readback):
                        with self.assertRaisesRegex(OSError,'complete kernel seals'):
                            _seal_code_descriptor(descriptor)
                finally:os.close(descriptor)

    def test_incomplete_builder_refuses_before_output_creation_and_no_mixed_selection(self):
        from tools.build_hia_core_workspace_pipeline import build
        from tools.compile_hia_core_workspace import compile_workspace
        with tempfile.TemporaryDirectory(prefix='hia-pipeline-cold-refusal-') as folder:
            root=Path(folder);compiler=root/'compiler';cold=root/'cold.json';output=root/'output'
            compiler.write_bytes(b'untrusted');cold.write_text('{}')
            with self.assertRaisesRegex(ValueError,'completed matching-source cold'):
                build(output,compiler,cold)
            self.assertFalse(output.exists())
            with self.assertRaisesRegex(ValueError,'no mixed image or fallback'):
                compile_workspace(b'{}',root/'graph',None,None,output,pipeline_manifest=root/'manifest')
            self.assertFalse(output.exists())

    def test_independent_VM_complete_packer_bytes_before_new_native_seed(self):
        self.assertEqual(SOURCE.read_text(),render_assembly(document()))
        from tools.qualify_hia_selfhost_cli import inspect_executable
        parts=(b'\xc3',b'\x31\xc0\xc3',b'\x90\xc3',b'\x90\x90\x31\xc0\xc3')
        wire=frame(*parts);wanted=expected_image(*parts)
        self.assertEqual(vm_pack(wire,len(wanted)+8),(len(wanted),wanted));inspect_executable(wanted)
        for bad,capacity,status in [(wire,len(wanted)-1,0xfffffffe),(wire+b'x',4096,0xffffffff),
            (frame(*parts,profile=0),4096,0xffffffff),(frame(*parts,profile=2),4096,0xffffffff),
            (frame(b'',*parts[1:]),4096,0xffffffff),(frame(parts[0],b'',*parts[2:]),4096,0xffffffff),
            (struct.pack('<Q',int.from_bytes(b'HIAWCP01','little'))+wire[8:],4096,0xffffffff),
            (b'',4096,0xffffffff)]:
            self.assertEqual(vm_pack(bad,capacity),(status,b'\xa5'*capacity))


class CoreWorkspacePipelineNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        CoreWorkspacePipelineSourceTests().test_independent_VM_complete_packer_bytes_before_new_native_seed()
        from tests.test_hia_core_workspace_json_native import CoreWorkspaceJsonSourceTests
        CoreWorkspaceJsonSourceTests().test_complete_independent_vm_before_any_native_image()
        from tests.test_hia_core_admission_native import VALID,borrowed_owner,interpreted,wire
        assert interpreted(wire(VALID))==0 and interpreted(wire(borrowed_owner()))==0xfffffff8
        from tools.qualify_hia_selfhost import build_seed,compile_stage
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        root=os.environ.get('HEPTA_HIA_WORKSPACE_PIPELINE_EVIDENCE')
        cls.temporary=None
        if root:cls.folder=Path(root);cls.folder.mkdir(mode=0o700)
        else:cls.temporary=tempfile.TemporaryDirectory(prefix='hia-workspace-pipeline-');cls.folder=Path(cls.temporary.name)
        seed,_=build_seed(cls.folder);source=(ROOT/'examples/hia_bootstrap/selfhost.hepta').read_bytes()
        first,_=compile_stage(cls.folder,'B1',seed,source,image_format='seed-shared')
        compiler,_=compile_stage(cls.folder,'B2',first,source);assert first.read_bytes()==compiler.read_bytes()
        def load(path):
            raw=path.read_bytes();return NativeHiaJsonImage(raw,sha256(raw).hexdigest())
        cls.compiler=load(compiler);images={}
        for name,path in [('workspace','core_workspace_json'),('admission','core_admission'),('frontend','core_json_frontend'),
                          ('packer','core_workspace_pipeline_packer'),('linker','elf_static_linker')]:
            image,_=compile_stage(cls.folder,name,compiler,(ROOT/'examples/hia_bootstrap'/ (path+'.hepta')).read_bytes())
            images[name]=image.read_bytes()
        cls.packer=NativeHiaJsonImage(images['packer'],sha256(images['packer']).hexdigest())
        cls.linker=NativeHiaJsonImage(images['linker'],sha256(images['linker']).hexdigest())
        from hepta.hia_core_workspace_json_native import NativeCoreWorkspaceJson
        cls.workspace=NativeCoreWorkspaceJson(images['workspace'],sha256(images['workspace']).hexdigest())
        parts=(images['workspace'],images['admission'],images['frontend'],compiler.read_bytes());wanted=expected_image(*parts)
        cls.parts=parts
        size,packed=cls.call(cls.packer,frame(*parts),BUNDLE_LIMIT,0)
        assert size==len(wanted) and packed==wanted
        cls.executable=cls.folder/'hia-workspace-compile';cls.executable.write_bytes(packed);cls.executable.chmod(0o700)
        cls.source_pins={name:sha256((ROOT/'examples/hia_bootstrap'/ (path+'.hepta')).read_bytes()).hexdigest()
            for name,path in [('workspace','core_workspace_json'),('admission','core_admission'),('frontend','core_json_frontend'),
                              ('packer','core_workspace_pipeline_packer'),('compiler','selfhost')]}
        (cls.folder/'development-build.json').write_text(json.dumps({'status':'DEVELOPMENT_NOT_COLD_QUALIFICATION',
            'source_sha256':cls.source_pins,'image_sha256':{n:sha256(v).hexdigest() for n,v in images.items()},
            'compiler_image_sha256':cls.compiler.image_sha256,'executable_sha256':sha256(packed).hexdigest(),
            'bundle_limit':BUNDLE_LIMIT,'compiler_caps_unchanged':True,'whole_native_delivery_qualified':False},indent=2)+'\n')
        cls.qualified_manifest=None

    def qualified_public_bridge(self):
        from tools.build_hia_core_workspace_pipeline import build
        cls=type(self)
        if cls.qualified_manifest is None:
            selected=os.environ.get('HEPTA_HIA_CORE_MODULE_GRAPH_COLD_REPORT')
            if not selected:self.skipTest('native public workspace custody requires matching cold report')
            cold=Path(selected);report=json.loads(cold.read_bytes())
            nested=json.loads(Path(report['nested_report']).read_bytes())
            compiler=Path(nested['generations'][-1]['produced_image'])
            executable=build(cls.folder/'qualified-public-bridge',compiler,cold)
            cls.qualified_manifest=executable.parent/'build.json'
        return cls.qualified_manifest

    def test_public_pipeline_seals_actual_native_code_without_named_constants(self):
        import fcntl
        from tools.compile_hia_core_workspace import compile_pipeline
        manifest=self.qualified_public_bridge();wire=json.dumps(project()).encode()
        expected=self.run_cli(wire);self.assertEqual((expected.returncode,expected.stderr),(0,b''))
        absent={'F_ADD_SEALS','F_GET_SEALS','F_SEAL_WRITE','F_SEAL_GROW','F_SEAL_SHRINK','F_SEAL_SEAL'}
        remaining={name:value for name,value in vars(fcntl).items() if name not in absent}
        with patch.dict(fcntl.__dict__,remaining,clear=True):
            image=compile_pipeline(wire,manifest,self.folder/'sealed-public-output')
        self.assertEqual(image.read_bytes(),expected.stdout)
        receipt=json.loads((image.parent/'workspace.receipt.json').read_bytes())
        self.assertIs(receipt['sealed_code_descriptor'],True)

    def test_public_pipeline_refuses_incomplete_seals_before_exec_and_closes_fd(self):
        import fcntl
        from tools.compile_hia_core_workspace import compile_pipeline
        manifest=self.qualified_public_bridge();opened=[];actual_create=os.memfd_create;actual_fcntl=fcntl.fcntl
        def create(*arguments,**keywords):
            descriptor=actual_create(*arguments,**keywords);opened.append(descriptor);return descriptor
        def incomplete(fd,command,*arguments):
            return 7 if command==1034 else actual_fcntl(fd,command,*arguments)
        output=self.folder/'refused-public-output'
        with patch.object(os,'memfd_create',side_effect=create),patch.object(fcntl,'fcntl',side_effect=incomplete), \
             patch('subprocess.run',side_effect=AssertionError('execution before complete kernel seals')) as execute:
            with self.assertRaisesRegex(OSError,'complete kernel seals'):
                compile_pipeline(json.dumps(project()).encode(),manifest,output)
            execute.assert_not_called()
        self.assertEqual(len(opened),1)
        for descriptor in opened:
            with self.assertRaises(OSError):os.fstat(descriptor)
        self.assertFalse(output.exists())

    @classmethod
    def tearDownClass(cls):
        if cls.temporary:cls.temporary.cleanup()

    @staticmethod
    def call(image,wire,capacity,scratch):
        source=ctypes.create_string_buffer(wire,max(1,len(wire)))
        output=ctypes.create_string_buffer(b'\xa5'*(capacity+64),capacity+64)
        state=ctypes.create_string_buffer(scratch+64);ctypes.memset(ctypes.addressof(state)+scratch,0x5a,64)
        status=image._entry(source,len(wire),output,capacity,state,scratch)
        assert output.raw[capacity:]==b'\xa5'*64 and state.raw[scratch:]==b'\x5a'*64
        return status,ctypes.string_at(output,status) if status<=capacity else output.raw[:capacity]

    @staticmethod
    def native_limits():
        resource.setrlimit(resource.RLIMIT_CORE,(0,0))
        resource.setrlimit(resource.RLIMIT_CPU,(10,10))
        resource.setrlimit(resource.RLIMIT_AS,(256<<20,256<<20))

    def run_cli(self,wire,*args,**kwargs):
        kwargs.setdefault('preexec_fn',self.native_limits)
        return subprocess.run([str(self.executable),*args],input=wire,capture_output=True,env={'PATH':''},timeout=20,**kwargs)

    def test_complete_Core_gate_is_mandatory_before_frontend_compiler_and_has_no_fallback(self):
        # The real four-image pipeline accepts this workspace. A selected Core
        # image refusal must stop it, even though the unchanged compiler would
        # admit it. This observes the actual native call, not manifest prose.
        wire=json.dumps(project()).encode()
        self.assertEqual(self.run_cli(wire).returncode,0)
        for status,expected in ((0xfffffff8,2),(0xfffffffe,3),(0xfffffffd,2)):
            admission=b'\xb8'+struct.pack('<I',status)+b'\xc3'
            parts=(self.parts[0],admission,*self.parts[2:])
            size,raw=self.call(self.packer,frame(*parts),BUNDLE_LIMIT,0)
            self.assertEqual((size,raw),(len(expected_image(*parts)),expected_image(*parts)))
            target=self.folder/('mandatory-core-gate-'+str(status));target.write_bytes(raw);target.chmod(0o700)
            result=subprocess.run([str(target)],input=wire,capture_output=True,env={'PATH':''},timeout=20,preexec_fn=self.native_limits)
            self.assertEqual((result.returncode,result.stdout,result.stderr),(expected,b'',b''))

    def test_copied_native_pipeline_and_actual_original_modified_projects(self):
        from hepta.hia_core_workspace_json_native import link_workspace
        from hepta.hia_program import execute_program
        from tools.generate_hia_elf_linker import MAGIC as LINK_MAGIC,WORKSPACE_BYTES as LINK_SCRATCH
        cases=[]
        for inc in (1,7):
            doc=project(inc);doc['modules'][0]['core']['functions'].append(f('start',[],['u32'],[],[
                b('entry',[],[c('a','u32',41),i('call',['a'],[('v','u32')],function='work')],ret('v'))]))
            doc['modules'][0]['exports']=['start'];wire=json.dumps(doc).encode()
            checked,_=link_workspace(wire,native=self.workspace);assembly=render_assembly(checked).encode()
            oracle=execute_program(checked,'start',[])['result'];status,obj=self.call(self.compiler,assembly,1<<20,1<<20)
            self.assertTrue(0<status<=1<<20);self.assertEqual(oracle,41+inc);cases.append((inc,wire,obj,oracle))
        copied=self.folder/'copied';copied.mkdir();target=copied/'compile'
        shutil.copyfile(self.executable,target);target.chmod(0o700);tracer=shutil.which('strace');self.assertIsNotNone(tracer)
        rows=[]
        with patch('json.loads',side_effect=AssertionError('host payload decoder')), \
             patch('hepta.hia_core_workspace_json_native.link_workspace',side_effect=AssertionError('host Core verification bridge')), \
             patch('hepta.hia_core_module_graph_native.link_workspace',side_effect=AssertionError('host materializer')), \
             patch('hepta.hia_agent_assembly.render_assembly',side_effect=AssertionError('host renderer')), \
             patch('hepta.hia_program.verify_program',side_effect=AssertionError('host semantic checker')):
            for inc,wire,wanted,oracle in cases:
                trace=copied/('project-'+str(inc)+'.trace')
                result=subprocess.run([tracer,'-f','-e','trace=execve,openat,clone,fork,vfork','-o',str(trace),str(target)],
                    input=wire,capture_output=True,env={'PATH':''},cwd=copied,timeout=20,preexec_fn=self.native_limits)
                self.assertEqual((result.returncode,result.stdout,result.stderr),(0,wanted,b''))
                text=trace.read_text();self.assertEqual(text.count('execve('),1)
                for forbidden in ('openat(','clone(','fork(','vfork('):self.assertNotIn(forbidden,text)
                entry=b'start';link_frame=struct.pack('<4Q',LINK_MAGIC,1,len(entry),0)+entry+struct.pack('<Q',len(wanted))+wanted
                size,elf=self.call(self.linker,link_frame,65536,LINK_SCRATCH);self.assertTrue(0<size<65536)
                folder=copied/('project-'+str(inc));folder.mkdir()
                payloads={'workspace.json':wire,'program.o':wanted,'linker.input':link_frame,'program.elf':elf}
                for name,data in payloads.items():(folder/name).write_bytes(data)
                executable=folder/'program.elf';executable.chmod(0o700)
                actual=subprocess.run([str(executable)],capture_output=True,env={'PATH':''},cwd=folder,timeout=3)
                self.assertEqual((actual.returncode,actual.stdout,actual.stderr),(oracle,b'',b''))
                rows.append({'increment':inc,'actual_kernel_exit':actual.returncode,'independent_Core_VM_result':oracle,
                    'empty_PATH_one_exec_no_open_or_child':True,'sha256':{n:sha256(v).hexdigest() for n,v in payloads.items()}})
        (self.folder/'actual-projects.json').write_text(json.dumps(rows,indent=2)+'\n')

    def test_v9_source_wrapper_frame_reaches_real_native_development_object(self):
        """Observe exact v9 frame -> sealed pipeline -> object -> real RX bytes.

        The independent seed/pipeline setup above is development-only; this
        must not advertise public manifest admission or replace a full cold run.
        """
        import time
        from hepta import hia_complete_pipeline_source as source
        from hepta.hia_program import execute_program, verify_program
        from hepta.hia_program_selfhost import _run, _sealed_executable
        from tools.hia_word_memory_cases import acyclic_program
        from tools.build_hia_core_workspace_pipeline import current_sources
        from tools.hia_selfhost_contract import CONTRACT_PATH
        before = current_sources()
        seed_receipt = json.loads((self.folder / 'B0.receipt.json').read_bytes())
        self.assertEqual(seed_receipt['support_contract_sha256'], before[CONTRACT_PATH])
        development = json.loads((self.folder / 'development-build.json').read_bytes())
        for name, path in (('workspace','core_workspace_json'), ('admission','core_admission'),
                           ('frontend','core_json_frontend'), ('packer','core_workspace_pipeline_packer'),
                           ('compiler','selfhost')):
            self.assertEqual(development['source_sha256'][name],
                             before['examples/hia_bootstrap/'+path+'.hepta'])
        folder = self.folder / 'v9-source-wrapper-development'
        folder.mkdir()
        rows = []
        for store_order, load_order, word in (
                ('le', 'be', 0xFEDCBA9876543210),
                ('be', 'le', 0x0123456789ABCDEF)):
            case = folder / store_order
            case.mkdir()
            program = acyclic_program()
            ops = program['functions'][0]['blocks'][0]['ops']
            ops[2]['attrs']['value'] = word
            ops[5]['op'] = 'buffer.store.u64.' + store_order
            ops[6]['op'] = 'buffer.load.u64.' + load_order
            checked = verify_program(program)
            independent = execute_program(checked, 'probe', [])
            expected = int.from_bytes(word.to_bytes(8, {'le':'little','be':'big'}[store_order]),
                                      {'le':'little','be':'big'}[load_order])
            self.assertEqual(independent['result'], expected)
            deadline = time.monotonic() + 20
            wire, context_raw = source._frame_core(checked, ROOT, deadline)
            context = json.loads(context_raw)
            self.assertEqual(context['core_schema'], program['schema'])
            self.assertEqual(json.loads(wire)['modules'][0]['core']['functions'],
                             program['functions'])
            self.assertEqual(context['canonical_core_sha256'], sha256(checked.canonical_bytes).hexdigest())
            pipeline_bytes = self.executable.read_bytes()
            descriptor, seals = _sealed_executable(pipeline_bytes)
            self.assertEqual(seals & 15, 15)
            try:
                obj, capture = _run(descriptor, wire, source._remaining(deadline), case,
                                    deadline=deadline)
                symbols = source._inspect_capture_and_object(wire, obj, capture, context, deadline)
            finally:
                os.close(descriptor)
            self.assertEqual(symbols['defined'], ['probe'])
            for name, raw in (('core.json', checked.canonical_bytes), ('workspace.json', wire),
                              ('source-context.json', context_raw), ('object.o', obj)):
                (case / name).write_bytes(raw)
            observation = observe_v9_loaded_object(self, case, obj, expected)
            # Negative policy is observed by the real pipeline, not by a
            # patched Python checker or a host-generated object.
            negatives = {}
            for label in ('old-schema', 'missing-write-effect', 'ended-loan'):
                bad = json.loads(wire)
                core = bad['modules'][0]['core']
                if label == 'old-schema':
                    core['schema'] = 'hepta.hia.program.v8'
                elif label == 'missing-write-effect':
                    core['functions'][0]['effects'].remove('write')
                else:
                    body = core['functions'][0]['blocks'][0]['ops']
                    body.insert(5, copy.deepcopy(body[-2]))
                rejected = self.run_cli(json.dumps(bad).encode())
                self.assertEqual((rejected.returncode, rejected.stdout, rejected.stderr), (2,b'',b''))
                negatives[label] = rejected.returncode
            rows.append({'store_order':store_order, 'load_order':load_order,
                         'Core_VM_result':independent['result'], 'manual_result':expected,
                         'pipeline_sha256':sha256(pipeline_bytes).hexdigest(),
                         'object_sha256':sha256(obj).hexdigest(),
                         'compiler_capture':capture, **observation, 'negative_controls':negatives})
        self.assertEqual(current_sources(), before)
        self.assertEqual(sha256(self.executable.read_bytes()).hexdigest(),
                         development['executable_sha256'])
        (folder/'qualification.json').write_text(json.dumps(
            {'status':'DEVELOPMENT_NATIVE_V9_WORD_MEMORY_PASS', 'cases':rows,
             'source_manifest_sha256':sha256(json.dumps(before, sort_keys=True,
                                                       separators=(',',':')).encode()).hexdigest(),
             'source_count':len(before), 'support_contract_sha256':before[CONTRACT_PATH],
             'development_build':development, 'public_manifest_qualified':False,
             'full_cold_qualified':False, 'whole_language_soundness_proved':False},
            indent=2, sort_keys=True)+'\n')

    def test_v9_word_memory_cross_module_pipeline_and_public_profile(self):
        from tools.compile_hia_core_workspace import compile_pipeline
        from tools.hia_word_memory_cases import (
            ORDERS, acyclic_program, instruction, param)

        manifest = self.qualified_public_bridge()
        metadata = json.loads(manifest.read_bytes())
        self.assertEqual(metadata['Core_profile'],
                         'primitive v8/v9; existing native compiler limits; ELF object only')
        cases = []
        for order, number in (('le', 0xFEDCBA9876543210),
                              ('be', 0x0123456789ABCDEF)):
            opposite = 'be' if order == 'le' else 'le'
            program = acyclic_program()
            entry = program['functions'][0]
            ops = entry['blocks'][0]['ops']
            ops[2]['attrs']['value'] = number
            ops[5]['op'] = 'buffer.store.u64.' + order
            ops[6]['op'] = 'buffer.load.u64.' + opposite
            arguments = [param('view', 'mutbuf'), param('offset', 'usize'),
                         param('value', 'u64')]
            helper = {'name': 'word_pair', 'params': arguments, 'returns': ['u64'],
                      'effects': ['read', 'write', 'trap'], 'entry': 'entry',
                      'blocks': [{'id': 'entry', 'params': copy.deepcopy(arguments),
                                  'ops': copy.deepcopy(ops[5:7]),
                                  'term': {'op': 'ret', 'values': ['result']}}]}
            entry['blocks'][0]['ops'] = ops[:5] + [
                instruction('call', ['view', 'offset', 'value'],
                            [('result', 'u64')], function='use_words')] + ops[7:]
            workspace = {'schema': 'hepta.hia.core-workspace.v1', 'entry': 'app',
                         'modules': [
                {'core': {'schema': program['schema'], 'module': 'app',
                          'functions': [entry]},
                 'imports': [{'alias': 'use_words', 'module': 'memory',
                              'symbol': 'word_pair'}], 'exports': ['probe']},
                {'core': {'schema': program['schema'], 'module': 'memory',
                          'functions': [helper]},
                 'imports': [], 'exports': ['word_pair']}]}
            expected = int.from_bytes(number.to_bytes(8, ORDERS[order]),
                                      ORDERS[opposite])
            cases.append((order, workspace, expected))

        # These selected routes receive wire bytes. A host semantic checker,
        # assembly renderer or workspace materializer cannot supply the answer.
        for order, workspace, expected in cases:
            wire = json.dumps(workspace, separators=(',', ':')).encode()
            with (patch('hepta.hia_program.verify_program',
                        side_effect=AssertionError('host Core checker')),
                  patch('hepta.hia_agent_assembly.render_assembly',
                        side_effect=AssertionError('host assembly renderer')),
                  patch('hepta.hia_core_module_graph_native.link_workspace',
                        side_effect=AssertionError('host workspace materializer')),
                  patch('hepta.hia_core_workspace_json_native.link_workspace',
                        side_effect=AssertionError('host workspace bridge'))):
                result = self.run_cli(wire)
                self.assertEqual((result.returncode, result.stderr), (0, b''))
                obj = compile_pipeline(wire, manifest, self.folder / ('v9-public-' + order))
            self.assertEqual(obj.read_bytes(), result.stdout)
            library = self.folder / ('v9-pipeline-' + order + '.so')
            subprocess.run(['ld', '-m', 'elf_x86_64', '-shared', '-z', 'defs',
                            '-z', 'noexecstack', str(obj), '-o', str(library), '-lc'],
                           check=True, capture_output=True)
            owner = ctypes.CDLL(str(library))
            function = owner.probe
            function.argtypes = []
            function.restype = ctypes.c_uint64
            self.assertEqual(function(), expected)

        for kind in ('older_schema', 'unknown_schema', 'mixed_schema',
                     'offset_type', 'ended_loan', 'effects', 'attrs'):
            bad = copy.deepcopy(cases[0][1])
            app, memory = bad['modules']
            main_ops = app['core']['functions'][0]['blocks'][0]['ops']
            helper = memory['core']['functions'][0]
            word_ops = helper['blocks'][0]['ops']
            if kind in ('older_schema', 'unknown_schema'):
                schema = 'hepta.hia.program.v8' if kind == 'older_schema' else 'hepta.hia.program.v10'
                for module in bad['modules']:
                    module['core']['schema'] = schema
            elif kind == 'mixed_schema':
                memory['core']['schema'] = 'hepta.hia.program.v8'
            elif kind == 'offset_type':
                word_ops[0]['args'][1] = 'value'
            elif kind == 'ended_loan':
                main_ops.insert(5, instruction('loan.end', ['view']))
            elif kind == 'effects':
                helper['effects'].remove('write')
            else:
                word_ops[0]['attrs'] = {'unchecked': True}
            with self.subTest(kind=kind):
                result = self.run_cli(json.dumps(bad).encode())
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (2, b'', b''))

    def test_semantic_policy_and_feature_refusals_keep_empty_stdout(self):
        cases=[b'',b'null',b'{}',b'\xff',b'{"entry":1,"entry":2}']
        for label in ('undefined','private','duplicate','empty-exports','old-version','nominal','invalid-private'):
            doc=project()
            if label=='undefined':doc['modules'][1]['core']['functions'][0]['blocks'][0]['ops'][1]['args'][0]='undefined_SSA'
            if label=='private':doc['modules'][1]['exports']=[]
            if label=='duplicate':doc['modules'].append(copy.deepcopy(doc['modules'][0]))
            if label=='empty-exports':doc['modules'][0]['exports']=[]
            if label=='old-version':
                for module in doc['modules']:module['core']['schema']='hepta.hia.program.v7'
            if label=='nominal':doc['modules'][0]['core']['types']=[]
            if label=='invalid-private':doc['modules'][1]['core']['functions'].append(f('unused',[],['u32'],[],[b('entry',[],[],ret('undefined'))]))
            cases.append(json.dumps(doc).encode())
        loan=f('start',[],['u32'],['alloc','read','write','trap'],[b('entry',[],[
            c('n','usize',1),i('buffer.new',['n'],[('owner','buffer')]),i('borrow.mut',['owner'],[('view','mutbuf')]),
            i('owner.drop',['owner']),c('zero','u32',0)],ret('zero'))])
        cases.append(json.dumps({'schema':'hepta.hia.core-workspace.v1','entry':'a','modules':[
            {'core':{'schema':'hepta.hia.program.v8','module':'a','functions':[loan]},'exports':['start'],'imports':[]}]}).encode())
        for wire in cases:
            with self.subTest(wire=wire):
                r=self.run_cli(wire);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b''))

    def test_actual_descriptor_memory_and_EINTR_controls(self):
        wire=json.dumps(project()).encode();wanted=self.run_cli(wire);self.assertEqual(wanted.returncode,0)
        tracer=shutil.which('strace');self.assertIsNotNone(tracer);trace=self.folder/'eintr.trace'
        result=subprocess.run([tracer,'-qq','-o',str(trace),'-e','inject=read:error=EINTR:when=1',
            '-e','inject=write:error=EINTR:when=1',str(self.executable)],input=wire,capture_output=True,env={'PATH':''},timeout=20)
        self.assertEqual((result.returncode,result.stdout,result.stderr),(0,wanted.stdout,b''));self.assertEqual(trace.read_bytes().count(b'(INJECTED)'),2)
        self.assertEqual(self.run_cli(wire,'unexpected').returncode,64)
        r=self.run_cli(b' '*(8<<20)+b'0');self.assertEqual((r.returncode,r.stdout),(3,b''))
        for descriptor in (0,1):
            r=self.run_cli(wire,preexec_fn=lambda fd=descriptor:os.close(fd));self.assertEqual((r.returncode,r.stdout),(4,b''))
        import resource
        def insufficient():resource.setrlimit(resource.RLIMIT_AS,(64<<20,64<<20))
        r=self.run_cli(wire,preexec_fn=insufficient);self.assertEqual((r.returncode,r.stdout),(4,b''))

    def test_actual_128_function_partial_output_and_129_semantic_refusal(self):
        doc=project()
        for n in range(126):doc['modules'][1]['core']['functions'].append(f('unused_'+str(n),[],['u32'],[],[b('entry',[],[c('v','u32',n)],ret('v'))]))
        wire=json.dumps(doc).encode();r=self.run_cli(wire);self.assertEqual(r.returncode,0);wanted=r.stdout;self.assertGreater(len(wanted),4096)
        over=copy.deepcopy(doc);over['modules'][1]['core']['functions'].append(f('one_past',[],['u32'],[],[b('entry',[],[c('v','u32',0)],ret('v'))]))
        r=self.run_cli(json.dumps(over).encode());self.assertEqual((r.returncode,r.stdout),(2,b''))
        import fcntl
        read_fd,write_fd=os.pipe()
        try:
            fcntl.fcntl(write_fd,fcntl.F_SETPIPE_SZ,4096)
            fcntl.fcntl(write_fd,fcntl.F_SETFL,fcntl.fcntl(write_fd,fcntl.F_GETFL)|os.O_NONBLOCK)
            result=subprocess.run([str(self.executable)],input=wire,stdout=write_fd,stderr=subprocess.PIPE,env={'PATH':''},timeout=20)
            os.close(write_fd);write_fd=-1;prefix=b''
            while chunk:=os.read(read_fd,65536):prefix+=chunk
            self.assertEqual((result.returncode,result.stderr),(4,b''));self.assertGreater(len(prefix),0)
            self.assertLess(len(prefix),len(wanted));self.assertEqual(prefix,wanted[:len(prefix)])
        finally:
            os.close(read_fd)
            if write_fd!=-1:os.close(write_fd)

    def test_native_packer_full_four_image_capacity_and_transactional_refusal(self):
        parts=(b'\x01'*(1<<20),b'\x02'*(1<<20),b'\x03'*(1<<20),b'\x04'*(1<<20));wanted=expected_image(*parts);wire=frame(*parts)
        self.assertEqual(self.call(self.packer,wire,BUNDLE_LIMIT,0),(len(wanted),wanted))
        for bad,capacity,status in [(wire,len(wanted)-1,0xfffffffe),(wire+b'x',BUNDLE_LIMIT,0xffffffff),
            (frame(*parts,profile=0),BUNDLE_LIMIT,0xffffffff),
            (frame(parts[0]+b'x',*parts[1:]),BUNDLE_LIMIT,0xffffffff),
            (frame(parts[0],parts[1]+b'x',*parts[2:]),BUNDLE_LIMIT,0xffffffff)]:
            self.assertEqual(self.call(self.packer,bad,capacity,0),(status,b'\xa5'*capacity))


if __name__=='__main__':unittest.main()
