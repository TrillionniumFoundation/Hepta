import hashlib, importlib.util, json, os, stat, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch

SPEC=importlib.util.spec_from_file_location('actual_receiver',Path(__file__).with_name('RECEIVE.py'))
M=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(M)
ROOT=Path(os.environ['HIA_STREAM_FIXTURE_ROOT']);ROOT.mkdir(mode=0o700)
CASES=[]

class StreamReceiveTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(tempfile.mkdtemp(prefix=self._testMethodName+'-',dir=ROOT))
        self.deadline=time.monotonic_ns()+15_000_000_000
        CASES.append({'id':self.id(),'root':str(self.root)})
    def pin(self,b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
    def receive(self,b,expected=None,name='Core.pack',target=None,now=time.monotonic_ns):
        r,w=os.pipe()
        try:
            assert os.write(w,b)==len(b);os.close(w);w=None
            return M.receive(r,target or self.root,name,expected or self.pin(b),self.deadline,now=now)
        finally:
            os.close(r)
            if w is not None:os.close(w)
    def assert_no_temp(self):self.assertEqual(list(self.root.glob('.*.transfer.*')),[])
    def test_complete_real_pipe_sha_and_single_inode(self):
        b=b'complete\x00binary\xffbytes';r=self.receive(b)
        self.assertEqual((self.root/'Core.pack').read_bytes(),b)
        self.assertEqual(r['file']['sha256'],self.pin(b)['sha256']);self.assertTrue(r['eof'])
        self.assertEqual(r['stage_readback']['sha256'],self.pin(b)['sha256'])
        self.assertEqual((self.root/'Core.pack').stat().st_nlink,1);self.assertEqual(stat.S_IMODE((self.root/'Core.pack').stat().st_mode),0o600);self.assert_no_temp()
    def test_complete_empty_real_pipe(self):
        self.assertEqual(self.receive(b'',name='Runtime.shallow')['received_bytes'],0);self.assert_no_temp()
    def test_truncated_stream_rejected_and_partial_removed(self):
        with self.assertRaisesRegex(ValueError,'truncated'):self.receive(b'a',self.pin(b'ab'))
        self.assertEqual(list(self.root.iterdir()),[])
    def test_extra_stream_rejected_and_partial_removed(self):
        with self.assertRaisesRegex(ValueError,'extra bytes'):self.receive(b'ab',self.pin(b'a'))
        self.assertEqual(list(self.root.iterdir()),[])
    def test_wrong_complete_hash_rejected(self):
        with self.assertRaisesRegex(ValueError,'hash differs'):self.receive(b'ab',self.pin(b'cd'))
        self.assertEqual(list(self.root.iterdir()),[])
    def test_existing_target_bytes_and_native_preserved(self):
        p=self.root/'Core.pack';p.write_bytes(b'original');before=M.native(p.lstat())
        with self.assertRaisesRegex(ValueError,'already exists'):self.receive(b'new')
        self.assertEqual(p.read_bytes(),b'original');self.assertEqual(M.native(p.lstat()),before);self.assert_no_temp()
    def test_existing_symlink_never_followed(self):
        other=self.root/'keep';other.write_bytes(b'original');(self.root/'Core.pack').symlink_to(other)
        before=M.native(other.stat())
        with self.assertRaisesRegex(ValueError,'already exists'):self.receive(b'new')
        self.assertEqual(other.read_bytes(),b'original');self.assertEqual(M.native(other.stat()),before);self.assert_no_temp()
    def test_unknown_and_traversal_names_rejected(self):
        for name in ['other.pack','../Core.pack','sub/Core.pack','Core.pack/','', '/Core.pack']:
            with self.subTest(name=name),self.assertRaisesRegex(ValueError,'closed original'):self.receive(b'x',name=name)
        self.assertEqual(list(self.root.iterdir()),[])
    def test_nonprivate_inbox_rejected(self):
        self.root.chmod(0o755)
        with self.assertRaisesRegex(ValueError,'private inbox'):self.receive(b'x')
        self.assertEqual(list(self.root.iterdir()),[])
    def test_alias_inbox_rejected(self):
        alias=self.root/'alias';target=self.root/'real';target.mkdir(mode=0o700);alias.symlink_to(target)
        with self.assertRaisesRegex(ValueError,'ordinary absolute'):self.receive(b'x',target=alias)
        self.assertEqual(list(target.iterdir()),[])
    def test_publication_race_preserves_competitor(self):
        link=M.os.link
        def competing(src,dst,**kw):
            p=self.root/dst;p.write_bytes(b'competitor')
            return link(src,dst,**kw)
        with patch.object(M.os,'link',competing),self.assertRaises(FileExistsError):self.receive(b'x')
        self.assertEqual((self.root/'Core.pack').read_bytes(),b'competitor');self.assert_no_temp()
    def test_invalid_length_and_sha_shapes(self):
        for expected in [{'bytes':True,'sha256':'0'*64},{'bytes':-1,'sha256':'0'*64},{'bytes':(2<<30)+1,'sha256':'0'*64},{'bytes':0,'sha256':'A'*64}]:
            with self.subTest(expected=expected),self.assertRaisesRegex(ValueError,'complete expected'):self.receive(b'',expected)
        self.assertEqual(list(self.root.iterdir()),[])
    def test_corruption_after_fsync_rejected_before_publication(self):
        fsync=M.os.fsync;link=M.os.link;links=[];changed=[]
        def corrupt(fd):
            fsync(fd)
            if stat.S_ISREG(os.fstat(fd).st_mode) and not changed:
                changed.append(True);os.pwrite(fd,b'X',0)
        def publish(*args,**kwargs):links.append(args);return link(*args,**kwargs)
        with patch.object(M.os,'fsync',corrupt),patch.object(M.os,'link',publish),self.assertRaisesRegex(ValueError,'staged complete readback hash'):
            self.receive(b'original')
        self.assertEqual(links,[]);self.assertEqual(list(self.root.iterdir()),[])
    def test_complete_staged_readback_occurs_before_link(self):
        link=M.os.link;reads=[];original_read=M.os.read
        def read(fd,count):
            data=original_read(fd,count)
            if stat.S_ISREG(os.fstat(fd).st_mode):reads.append(data)
            return data
        def publish(*args,**kwargs):
            self.assertEqual(b''.join(reads),b'original');return link(*args,**kwargs)
        with patch.object(M.os,'read',read),patch.object(M.os,'link',publish):self.receive(b'original')
        self.assert_no_temp()
    def boundary(self,delta,success):
        clock=[time.monotonic_ns()];real_fsync=M.os.fsync;observed=[]
        def actual_write_then_advance(fd):
            real_fsync(fd)
            if stat.S_ISDIR(os.fstat(fd).st_mode):
                observed.append((self.root/'Core.pack').read_bytes());clock[0]=self.deadline+delta
        with patch.object(M.os,'fsync',actual_write_then_advance):
            if success:self.assertTrue(self.receive(b'real-published-bytes',now=lambda:clock[0])['published'])
            else:
                with self.assertRaisesRegex(ValueError,'deadline'):self.receive(b'real-published-bytes',now=lambda:clock[0])
        self.assertEqual(observed,[b'real-published-bytes']);self.assertEqual((self.root/'Core.pack').read_bytes(),b'real-published-bytes');self.assert_no_temp()
    def test_real_publication_before_deadline(self):self.boundary(-1,True)
    def test_real_publication_exact_deadline_rejected(self):self.boundary(0,False)
    def test_real_publication_after_deadline_rejected(self):self.boundary(1,False)

if __name__=='__main__':
    try:unittest.main(verbosity=2)
    finally:(ROOT/'FIXTURE_INDEX.json').write_text(json.dumps(CASES,sort_keys=True,indent=2)+'\n')
