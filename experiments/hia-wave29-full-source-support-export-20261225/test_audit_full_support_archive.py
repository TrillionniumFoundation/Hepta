import gzip
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest

from audit_full_support_archive import audit, sha, SUPPORT

class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)

    def fixture(self, entries=None, declared=None, root="source/"):
        data=b"benign fixture"
        if declared is None: declared={"example.txt":sha(data)}
        support=json.dumps({"source_identity":{"files":declared}}).encode()
        if entries is None: entries=[("example.txt",data,tarfile.REGTYPE)]
        blob=io.BytesIO()
        with tarfile.open(fileobj=blob, mode="w") as tar:
            for name,content,kind in [*entries,(SUPPORT,support,tarfile.REGTYPE)]:
                m=tarfile.TarInfo(root+name);m.type=kind
                m.size=len(content) if kind==tarfile.REGTYPE else 0
                tar.addfile(m,io.BytesIO(content) if m.size else None)
        compressed=gzip.compress(blob.getvalue(),mtime=0)
        pieces=[compressed[:40],compressed[40:]]
        stem="fixture.tar.gz";parts=[]
        for i,b in enumerate(pieces):
            name=stem+f".part{i:03d}";(self.root/name).write_bytes(b)
            parts.append({"path":name,"bytes":len(b),"sha256":sha(b)})
        p=self.root/(stem+".parts.json")
        p.write_text(json.dumps({"archive":{"bytes":len(compressed),"sha256":sha(compressed)},"parts":parts}))
        return p,sha(compressed),sha(support)

    def test_success(self):
        d=audit(*self.fixture())
        self.assertEqual((d["regular_member_count"],d["source_pin_count"],d["part_count"]),(2,1,2))
        self.assertFalse(d["native_execution_qualified"])

    def test_wrong_part_hash(self):
        a=self.fixture();p=self.root/"fixture.tar.gz.part000";b=p.read_bytes();p.write_bytes(b[:-1]+bytes([b[-1]^1]))
        with self.assertRaisesRegex(ValueError,"part hash mismatch"):audit(*a)

    def test_wrong_archive_pin(self):
        p,_,s=self.fixture()
        with self.assertRaisesRegex(ValueError,"archive declaration mismatch"):audit(p,"0"*64,s)

    def test_wrong_support_pin(self):
        p,h,_=self.fixture()
        with self.assertRaisesRegex(ValueError,"support identity mismatch"):audit(p,h,"0"*64)

    def test_noncanonical_root(self):
        with self.assertRaisesRegex(ValueError,"source/ archive root"):audit(*self.fixture(root="wrong/"))

    def test_duplicate_member(self):
        r=("example.txt",b"benign fixture",tarfile.REGTYPE)
        with self.assertRaisesRegex(ValueError,"duplicate member"):audit(*self.fixture(entries=[r,r]))

    def test_nonregular_member(self):
        with self.assertRaisesRegex(ValueError,"nonregular"):audit(*self.fixture(entries=[("example.txt",b"",tarfile.SYMTYPE)]))

    def test_extra_member(self):
        with self.assertRaisesRegex(ValueError,"roster differ"):
            audit(*self.fixture(entries=[("example.txt",b"benign fixture",tarfile.REGTYPE),("extra.txt",b"",tarfile.REGTYPE)]))

    def test_missing_member(self):
        with self.assertRaisesRegex(ValueError,"roster differ"):audit(*self.fixture(entries=[]))

    def test_changed_member(self):
        with self.assertRaisesRegex(ValueError,"pinned member digest mismatch"):
            audit(*self.fixture(entries=[("example.txt",b"changed",tarfile.REGTYPE)]))

    def test_part_order(self):
        p,h,s=self.fixture();d=json.loads(p.read_text());d["parts"].reverse();p.write_text(json.dumps(d))
        with self.assertRaisesRegex(ValueError,"part ordering"):audit(p,h,s)

if __name__=="__main__": unittest.main()
