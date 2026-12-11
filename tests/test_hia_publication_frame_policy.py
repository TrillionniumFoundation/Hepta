"""Complete source and ordered ABI relationships for publication frame policy."""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
from hepta.hia_agent_assembly import _parse_assembly_document
from tools.generate_hia_core_register_bindings import function
from tools import generate_hia_publication_env_admission as first
from tools import generate_hia_publication_loader_admission as previous
from tools import generate_hia_publication_frame_policy as frame

ROOT = Path(__file__).resolve().parents[1]

def identity(path):
    s = path.lstat()
    return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)

def instructions(path, start, end):
    output = subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64','-M','intel',
                                      '--start-address='+str(start),'--stop-address='+str(end),str(path)],text=True)
    result = []
    for line in output.splitlines():
        parts = line.split('\t')
        if len(parts) < 3 or not re.fullmatch(r'\s*[0-9a-f]+:',parts[0]):
            continue
        text = ' '.join(parts[-1].split('#',1)[0].split())
        if not text:
            continue
        mnemonic = text.split()[0]
        result.append(mnemonic if mnemonic.startswith('j') else text)
    return result

class PublicationFramePolicySourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = frame.fixture(ROOT)
        cls.current = {p:(ROOT/p).read_bytes() for p in frame.NATIVE_PATHS}
        cls.first_old = first.fixture(ROOT)
        _,cls.before_carrier,cls.after_carrier,_ = frame.adapter_transform(cls.old[frame.ADAPTER])

    def test_complete_predecessors_and_current_replay(self):
        self.assertEqual({p:(len(raw),sha256(raw).hexdigest()) for p,raw in self.old.items()},frame.BASE)
        self.assertEqual(frame.generated(ROOT),self.current)
        for path in frame.NATIVE_PATHS:
            self.assertEqual(frame.predecessor(path,self.current[path],ROOT),self.old[path])
            self.assertEqual(frame.predecessor(path,self.old[path],ROOT),self.old[path])

    def test_policy_bodies_and_original_packer_business_bodies_are_retained(self):
        old,new = self.old[frame.SOURCE].decode(),self.current[frame.SOURCE].decode()
        for name in re.findall(r'^fn (\w+)\(',old,re.M):
            target = 'f0_before_publication_frame_policy' if name == 'f0' else name
            original = function(old,name).group()
            if name == 'f0':
                original = original.replace('fn f0(','fn '+target+'(',1)
            self.assertEqual(function(new,target).group(),original,name)
        original,new = self.first_old[first.PACKER].decode(),self.current[frame.PACKER].decode()
        self.assertEqual(original.splitlines()[0],new.splitlines()[0])
        self.assertEqual(re.findall(r'^fn (\w+)\(',new,re.M),['f'+str(i) for i in range(29)])
        for index in (*range(5),*range(17,29)):
            name='f'+str(index)
            self.assertEqual(function(new,name).group(),function(original,name).group(),name)

    def test_carrier_size_exports_holes_and_every_other_byte_are_retained(self):
        old,new = self.before_carrier,self.after_carrier
        self.assertEqual(len(old),14684)
        self.assertEqual(len(new),len(old))
        self.assertEqual(frame.FUNCTION_SPANS,((0x1d5a,0x1f23),(0x3757,0x395c)))
        self.assertEqual(sum(end-start for start,end in frame.FUNCTION_SPANS),974)
        cursor=0
        for start,end in frame.FUNCTION_SPANS:
            self.assertEqual(new[cursor:start],old[cursor:start])
            self.assertNotEqual(new[start:end],old[start:end])
            cursor=end
        self.assertEqual(new[cursor:],old[cursor:])
        for at in (first.OWNER_HOLE,*frame.ADDRESS_HOLES):
            self.assertEqual(old[at:at+4],bytes(4))
            self.assertEqual(new[at:at+4],bytes(4))
        self.assertEqual(new[1217:1222],b'\xb9\x80\x20\x00\x00')
        self.assertEqual(first.assembled_text(self.current[frame.ADAPTER])[0],new)

    def test_ordered_mechanical_identity_checks_match_both_predecessors(self):
        with TemporaryDirectory(prefix='hia-frame-ordered-') as directory:
            old,new = Path(directory)/'old.flat',Path(directory)/'new.flat'
            old.write_bytes(self.before_carrier);new.write_bytes(self.after_carrier)
            original = instructions(old,0x1da2,0x1e64)
            self.assertEqual(original,instructions(old,0x37b5,0x3877))
            start=self.after_carrier.index(b'\x4d\x85\xe4',*frame.FUNCTION_SPANS[0])
            current=instructions(new,start,frame.FUNCTION_SPANS[0][1])
            self.assertEqual(current[:len(original)],original)
            self.assertEqual(original.count('syscall'),1)
            self.assertEqual(current[len(original):len(original)+2],['xor eax,eax','ret'])

    def test_read_only_decisions_and_original_compiler_limits(self):
        doc = _parse_assembly_document(self.current[frame.SOURCE])
        for f in doc['functions']:
            if f['name'] in {'publication_frame_command','publication_frame_result'}:
                for block in f['blocks']:
                    for op in block['ops']:
                        self.assertNotIn(op['op'],('buffer.store','buffer.fill','buffer.copy'),(f['name'],op))
        for path in (frame.SOURCE,frame.PACKER):
            previous.check_program(self.current[path])
        packer = _parse_assembly_document(self.current[frame.PACKER])
        for f in packer['functions']:
            if f['name'] not in {'f'+str(i) for i in range(5,17)}:
                continue
            self.assertEqual(len(f['blocks']),1)
            for op in f['blocks'][0]['ops']:
                self.assertIn(op['op'],('const','int.add.wrap','int.cast','call'),op)
                if op['op']=='call':
                    self.assertIn(op.get('attrs',{}).get('function'),('f17','f28'))

    def test_read_only_generation_keeps_complete_source_and_fixture_identity(self):
        paths=(*frame.NATIVE_PATHS,first.FIXTURE,previous.FIXTURE,frame.FIXTURE)
        before={p:((ROOT/p).read_bytes(),identity(ROOT/p)) for p in paths}
        self.assertEqual(frame.generated(ROOT),self.current)
        self.assertEqual(before,{p:((ROOT/p).read_bytes(),identity(ROOT/p)) for p in paths})

    def test_three_full_inverses_compose_without_physical_native_endpoints(self):
        with TemporaryDirectory(prefix='hia-frame-history-') as directory:
            root=Path(directory)
            for name in (first.FIXTURE,previous.FIXTURE,frame.FIXTURE):
                target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(ROOT/name,target)
            current=dict(self.current);current['ordinary-other-source']=b'unchanged'
            stage1=frame.retained_reader(current.__getitem__,root)
            self.assertEqual({p:stage1(p) for p in frame.NATIVE_PATHS},self.old)
            stage2=previous.retained_reader(stage1,root)
            self.assertEqual({p:stage2(p) for p in frame.NATIVE_PATHS},previous.fixture(root))
            stage3=first.retained_reader(stage2,root)
            self.assertEqual({p:sha256(stage3(p)).hexdigest() for p in frame.NATIVE_PATHS},first.BASE_SHA)
            self.assertEqual(stage3('ordinary-other-source'),b'unchanged')

    def test_full_inverse_and_strict_current_reader_refuse_unrecorded_content(self):
        for path,raw in self.current.items():
            with self.subTest(path=path),self.assertRaises(ValueError):
                frame.predecessor(path,raw+b'\n',ROOT)
        with self.assertRaises(ValueError):
            frame.predecessor('unrelated-path',b'ordinary source',ROOT)
        wrong=dict(self.current);wrong[frame.SOURCE]+=b'\n'
        with self.assertRaises(ValueError):
            frame.retained_reader(wrong.__getitem__,ROOT)
        with self.assertRaises(ValueError):
            previous.retained_reader(previous.fixture(ROOT).__getitem__,ROOT)

if __name__=='__main__':
    unittest.main()
