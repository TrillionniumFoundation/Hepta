"""Full source inverses and actual generation packer/library binding controls."""
from __future__ import annotations
import ctypes,fcntl,json,mmap,os,re,struct,unittest
from pathlib import Path
from hashlib import sha256
from tools import generate_hia_prepare_admission as admission
from tools import generate_hia_prepare_admission_packer as packer
from tools import hia_prepare_admission_release_successor as release
from tools.hia_native_toolchain_binding import parse_graph,encode_graph
from tools.generate_hia_core_register_bindings import function
from tools.build_hia_source_build import _run_captured
from tests.test_hia_prepare_admission import request,BAD

ROOT=Path(__file__).resolve().parents[1]

def pin(raw):return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}
def identity(path):
    s=path.lstat()
    return(s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)

class PrepareAdmissionReleaseSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw={p:(ROOT/p).read_bytes() for p in release.NATIVE_PATHS}

    def test_exact_five_native_paths_have_complete_predecessors(self):
        self.assertEqual(len(release.NATIVE_PATHS),5)
        for path,raw in self.raw.items():
            self.assertEqual(pin(raw),release.CONSTANTS['after'][path])
            self.assertEqual(pin(release.predecessor(path,raw)),release.CONSTANTS['before'][path])
        self.assertEqual(release.checked_relations(ROOT)['native_paths'],5)

    def test_original_21_packer_functions_survive_whole(self):
        before=packer.predecessor(self.raw[packer.SOURCE]).decode()
        after=self.raw[packer.SOURCE].decode()
        names=re.findall(r'^fn (\w+)\(',before,re.M)
        self.assertEqual(names,['f'+str(i) for i in range(21)])
        for name in names:
            target=name if name!='f0' else 'f0_before_admission_pack'
            expected=function(before,name).group()
            if name=='f0':expected=expected.replace('fn f0(','fn '+target+'(',1)
            self.assertEqual(function(after,target).group(),expected)
        self.assertEqual(packer.transform(before.encode()),self.raw[packer.SOURCE])
        self.assertEqual(after.splitlines()[0],before.splitlines()[0])

    def test_complete_graph_retains_all_768_operations_and_edges(self):
        raw=self.raw[release.GRAPH];old=release.graph_predecessor(raw)
        pubs,now=parse_graph(raw);old_pubs,previous=parse_graph(old)
        self.assertEqual((pubs,len(now),max(n[1] for n in now)),(1,768,521))
        self.assertEqual(old_pubs,pubs)
        changes={r['index']:r for r in release.CONSTANTS['literal_changes']}
        self.assertEqual(len(changes),19)
        for i,(a,b) in enumerate(zip(previous,now,strict=True)):
            self.assertEqual(a[:3],b[:3])
            if i in changes:
                row=changes[i]
                self.assertEqual(a,(12,row['handle'],(),bytes.fromhex(row['before'])))
                self.assertEqual(b,(12,row['handle'],(),bytes.fromhex(row['after'])))
            else:self.assertEqual(a,b)
        self.assertEqual(release.graph_forward(old),raw)
        self.assertEqual(len(old),len(raw))
        self.assertLessEqual(len(raw),1<<20)

    def test_complete_metadata_keeps_old_bytes_and_separates_scopes(self):
        raw=self.raw[release.METADATA];record=release.metadata(raw)
        old=release.metadata_predecessor(raw)
        self.assertEqual(old,record['historical']['utf8'].encode())
        self.assertEqual(pin(old),release.CONSTANTS['before'][release.METADATA])
        self.assertEqual(len(old),46547)
        self.assertFalse(record['later_compiler_admission_migrated'])
        self.assertFalse(record['complete_generation_semantics_qualified'])
        self.assertFalse(record['whole_native_release_qualified'])
        self.assertFalse(record['old_semantic_qualifications_transferred'])
        self.assertEqual(record['source_domain_additions'],[])
        self.assertEqual(record['source_domain_removals'],[])
        self.assertEqual(record['native_construction']['report']['native_call_count'],85)
        self.assertEqual(record['admission_control']['methods'],20)
        self.assertEqual(record['admission_control']['skipped'],0)

    def test_all_recorded_current_native_module_budgets_are_original(self):
        record=release.metadata(self.raw[release.METADATA])['native_construction']['report']
        self.assertEqual(len(record['modules']),36)
        for row in record['modules']:
            self.assertTrue(row['two_builds_identical'])
            self.assertLessEqual(row['source']['bytes'],1<<20)
            self.assertLessEqual(row['flat']['bytes'],1<<20)
            stats=row['stats']
            for key,bound in [('functions',128),('blocks',1536),('operations',8192),('max_function_blocks',256)]:
                self.assertLessEqual(stats[key],bound,(row['path'],key))
        self.assertEqual(len(record['source_files']),43)

    def test_readonly_generation_changes_neither_bytes_nor_identity(self):
        before={p:((ROOT/p).read_bytes(),identity(ROOT/p)) for p in release.NATIVE_PATHS}
        self.assertEqual(release.generated(ROOT),self.raw)
        for p,(raw,witness) in before.items():
            self.assertEqual((ROOT/p).read_bytes(),raw)
            self.assertEqual(identity(ROOT/p),witness)

    def test_historical_read_scope_is_explicit_and_path_bounded(self):
        values={**self.raw,'outside.bin':b'not a native source'}
        previous=release.retained_reader(values.__getitem__)
        for p in release.NATIVE_PATHS:
            self.assertEqual(pin(previous(p)),release.CONSTANTS['before'][p])
        self.assertEqual(previous('outside.bin'),values['outside.bin'])
        with self.assertRaises(ValueError):release.predecessor('outside.bin',b'anything')
        for p in release.NATIVE_PATHS:
            bad=dict(values);bad[p]+=b'\n'
            with self.subTest(path=p),self.assertRaises(ValueError):
                release.checked_relations(read=bad.__getitem__)

    def test_full_graph_metadata_and_packer_inverses_refuse_mutations(self):
        raw=self.raw[release.GRAPH];pubs,nodes=parse_graph(raw)
        for row in release.CONSTANTS['literal_changes']:
            changed=list(nodes);i=row['index'];op,h,args,data=changed[i]
            changed[i]=(op,h,args,bytes([data[0]^1])+data[1:])
            with self.subTest(label=row['label']),self.assertRaises(ValueError):
                release.graph_predecessor(encode_graph(pubs,changed))
        changed=list(nodes);op,h,args,data=changed[1]
        changed[1]=(op,h,tuple([args[0]^1,*args[1:]]),data)
        with self.assertRaises(ValueError):release.graph_predecessor(encode_graph(pubs,changed))
        for p in (release.METADATA,packer.SOURCE):
            with self.subTest(path=p),self.assertRaises(ValueError):
                release.predecessor(p,self.raw[p]+b'\n')
        metadata=json.loads(self.raw[release.METADATA]);metadata['whole_native_release_qualified']=True
        with self.assertRaises(ValueError):
            release.metadata((json.dumps(metadata,sort_keys=True,indent=2)+'\n').encode())

class PrepareAdmissionReleaseNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build_dir=Path(os.environ['HIA_PREPARE_ADMISSION_CONSTRUCTION']).resolve(strict=True)
        cls.output=Path(os.environ['HIA_PREPARE_ADMISSION_RELEASE_EVIDENCE']).absolute()
        cls.output.mkdir(mode=0o700)
        cls.build=json.loads((cls.build_dir/'BUILD.json').read_bytes())
        cls.record=release.metadata((ROOT/release.METADATA).read_bytes())
        cls.old_record=json.loads(cls.record['historical']['utf8'])
        cls.rows=[]
        members=['BUILD.json','old-packer-wrapper.elf','new-packer-wrapper.elf',
                 'historical-dso.stdout','current-dso.stdout','old-owner.stdout',
                 'current-object.input','current-flat.input',
                 'retained-object-current-images.stdout','retained-flat-current-images.stdout',
                 'current-object.stdout','current-flat.stdout']
        owner_index=next(i for i,r in enumerate(cls.build['modules']) if r['path']==admission.SOURCE)
        cls.owner_member='module-'+str(owner_index).zfill(2)+'-a.stdout'
        members.extend('module-'+str(i).zfill(2)+'-a.stdout' for i in range(36))
        sources=[ROOT/p for p in release.NATIVE_PATHS]
        sources += [ROOT/'tools/generate_hia_prepare_admission.py',
                    ROOT/'tools/generate_hia_prepare_admission_packer.py',
                    ROOT/release.SELF,ROOT/'tools/generate_hia_prepare_admission_release.py',
                    Path(__file__).resolve()]
        cls.captured={p:(p.read_bytes(),identity(p)) for p in [*[cls.build_dir/n for n in members],*sources]}
        cls.old_wrapper=cls.captured[cls.build_dir/'old-packer-wrapper.elf'][0]
        cls.new_wrapper=cls.captured[cls.build_dir/'new-packer-wrapper.elf'][0]
        assert pin(cls.old_wrapper)==cls.old_record['wrappers']['generation_lease_owner_public_generation_packer']
        assert pin(cls.new_wrapper)==cls.build['wrappers']['generation_lease_owner_public_generation_packer']
        cls.libraries={};cls.library_fds=[]
        signature=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_void_p,ctypes.c_uint64,ctypes.c_void_p,ctypes.c_uint64]
        names={1:'hia_generation_lease_clang_prepare',0:'hia_generation_lease_clang_prepare_bind',
               2:'hia_generation_lease_clang_prepare_exception'}
        for label,name in [('before','historical-dso.stdout'),('after','current-dso.stdout')]:
            raw=cls.captured[cls.build_dir/name][0]
            fd=os.memfd_create('hia-prepare-qualified-'+label,os.MFD_ALLOW_SEALING)
            cls.library_fds.append(fd)
            at=0
            while at<len(raw):
                written=os.write(fd,raw[at:])
                if written<=0:raise OSError('short native library descriptor write')
                at+=written
            fcntl.fcntl(fd,getattr(fcntl,'F_ADD_SEALS',1033),15)
            assert fcntl.fcntl(fd,getattr(fcntl,'F_GET_SEALS',1034))&15==15
            library=ctypes.CDLL('/proc/self/fd/'+str(fd))
            entries={}
            for mode,symbol in names.items():
                fn=getattr(library,symbol);fn.restype=ctypes.c_uint32;fn.argtypes=signature;entries[mode]=fn
            cls.libraries[label]=(library,entries)
        cls.workspace=mmap.mmap(-1,1<<29,prot=mmap.PROT_READ|mmap.PROT_WRITE)
        cls.waddr=ctypes.addressof(ctypes.c_char.from_buffer(cls.workspace))

    @classmethod
    def tearDownClass(cls):
        unchanged=all(p.read_bytes()==raw and identity(p)==witness for p,(raw,witness) in cls.captured.items())
        report={'scope':'actual packers and three exported library admission bindings',
                'complete_generation_semantics_qualified':False,'whole_native_release_qualified':False,
                'source_and_products_unchanged':unchanged,'observations':cls.rows,
                'inputs':{str(p):{**pin(raw),'identity':witness} for p,(raw,witness) in cls.captured.items()}}
        (cls.output/'observations.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
        for fd in cls.library_fds:os.close(fd)
        if not unchanged:raise AssertionError('native release control input changed')

    def process(self,program,wire,label):
        r=_run_captured(program,None,wire,self.output)
        self.rows.append({'test':self._testMethodName,'kind':'sealed-native-process','label':label,
                          'program':pin(program),'input':pin(wire),'output':pin(r.stdout),
                          'stderr':pin(r.stderr),'returncode':r.returncode})
        return r

    def test_both_real_packer_modes_change_only_the_admission_span(self):
        for kind,base in [('object',64),('flat',0)]:
            wire=(self.build_dir/('current-'+kind+'.input')).read_bytes()
            old=self.process(self.old_wrapper,wire,'old-'+kind)
            new=self.process(self.new_wrapper,wire,'new-'+kind)
            self.assertEqual((old.returncode,old.stderr),(0,b''))
            self.assertEqual((new.returncode,new.stderr),(0,b''))
            self.assertEqual(old.stdout,(self.build_dir/('retained-'+kind+'-current-images.stdout')).read_bytes())
            self.assertEqual(new.stdout,(self.build_dir/('current-'+kind+'.stdout')).read_bytes())
            start,end=base+admission.BEGIN,base+admission.END
            self.assertEqual(old.stdout[:start],new.stdout[:start])
            self.assertEqual(old.stdout[end:],new.stdout[end:])
            self.assertEqual(old.stdout[start:end],admission.ORIGINAL_GUARD)
            self.assertEqual(new.stdout[start:end],admission.transport())

    def test_original_packer_rejections_preserve_full_native_process_results(self):
        original=(self.build_dir/'current-object.input').read_bytes()
        cases=[b'',original[:7],original[:255],original[:-1],original+b'\0',b'X'+original[1:]]
        for offset,values in ((8,(0,28,30,(1<<64)-1)),(16,(0,4194305,(1<<64)-1)),(248,(2,(1<<64)-1))):
            for value in values:
                raw=bytearray(original);struct.pack_into('<Q',raw,offset,value);cases.append(bytes(raw))
        for i,wire in enumerate(cases):
            a=self.process(self.old_wrapper,wire,'old-refusal-'+str(i))
            b=self.process(self.new_wrapper,wire,'new-refusal-'+str(i))
            self.assertNotEqual(a.returncode,0)
            self.assertEqual((a.returncode,a.stdout,a.stderr),(b.returncode,b.stdout,b.stderr))

    def test_actual_loaded_libraries_bind_the_full_correct_HIA_owner(self):
        for label,(_,entries) in self.libraries.items():
            base=ctypes.cast(entries[1],ctypes.c_void_p).value
            for mode,offset in ((0,8),(1,0),(2,13)):
                self.assertEqual(ctypes.cast(entries[mode],ctypes.c_void_p).value,base+offset)
            guard=ctypes.string_at(base+admission.BEGIN,admission.END-admission.BEGIN)
            self.assertEqual(guard,admission.ORIGINAL_GUARD if label=='before' else admission.transport())
            relative=int.from_bytes(ctypes.string_at(base+admission.POLICY_DISPLACEMENT,4),'little',signed=True)
            address=base+admission.POLICY_RETURN+relative
            member='old-owner.stdout' if label=='before' else self.owner_member
            image=(self.build_dir/member).read_bytes()
            self.assertEqual(ctypes.string_at(address,len(image)),image)
            self.rows.append({'test':self._testMethodName,'kind':'loaded-library-full-image-binding',
                              'library':label,'owner':pin(image),'guard':pin(guard),
                              'original_relative_slot':admission.POLICY_DISPLACEMENT})

    def test_three_real_library_exports_keep_original_early_refusals(self):
        for mode,op in ((0,0),(1,1),(2,0)):
            raw=request(mode,op)
            cases=[b'X'+raw[1:],raw[:-1],raw+b'\0',b'',b'X'*len(raw)]
            for i,wire in enumerate(cases):
                source=ctypes.create_string_buffer(wire)
                out=ctypes.create_string_buffer(b'\xa5'*2048,2048)
                result=[]
                for label,(_,entries) in self.libraries.items():
                    code=entries[mode](source,len(wire),out,2048,self.waddr,1<<29)
                    result.append(code);self.assertEqual(code,BAD)
                    self.assertEqual(source.raw[:len(wire)],wire)
                    self.assertEqual(out.raw,b'\xa5'*2048)
                self.rows.append({'test':self._testMethodName,'kind':'real-library-refusal','mode':mode,
                                  'case':i,'input':pin(wire),'results':result})
            source=ctypes.create_string_buffer(raw);out=ctypes.create_string_buffer(2048)
            for label,(_,entries) in self.libraries.items():
                for args in ((0,len(raw),out,2048,self.waddr,1<<29),
                             (source,len(raw),0,2048,self.waddr,1<<29),
                             (source,len(raw),out,2048,0,1<<29),
                             (source,len(raw),out,2048,self.waddr,(1<<29)-1)):
                    code=entries[mode](*args);self.assertEqual(code,BAD)
                    self.rows.append({'test':self._testMethodName,'kind':'real-library-physical-refusal',
                                      'library':label,'mode':mode,'result':code})

    def test_flat_output_contains_all_29_complete_actual_algorithm_images(self):
        raw=(self.build_dir/'current-flat.stdout').read_bytes()
        modules={r['path']:(i,r) for i,r in enumerate(self.build['modules'])}
        roles=self.old_record['algorithm_roles']
        at=(8830+15)&~15
        for role in roles:
            index,row=modules[role['path']]
            image=(self.build_dir/('module-'+str(index).zfill(2)+'-a.stdout')).read_bytes()
            self.assertEqual(pin(image),row['flat'])
            self.assertEqual(raw[at:at+len(image)],image,role['path'])
            at=(at+len(image)+15)&~15
        relative=int.from_bytes(raw[admission.POLICY_DISPLACEMENT:admission.POLICY_RETURN],'little',signed=True)
        self.assertEqual(admission.POLICY_RETURN+relative,8832)

if __name__=='__main__':unittest.main()
