import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from build_full_support_archive import build
from audit_full_support_archive import audit,SUPPORT

class BuilderTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name);self.source=self.root/"source"
        p=self.source/SUPPORT;p.parent.mkdir(parents=True)
        data=b"test";(self.source/"example.txt").write_bytes(data)
        raw=json.dumps({"source_identity":{"files":{"example.txt":hashlib.sha256(data).hexdigest()}}}).encode()
        p.write_bytes(raw);self.pin=hashlib.sha256(raw).hexdigest()

    def test_exact_repeat_and_readback(self):
        a=self.root/"a";b=self.root/"b"
        x=build(self.source,a,self.pin);y=build(self.source,b,self.pin)
        self.assertEqual(x,y)
        self.assertEqual((a/"FULL-SOURCE-SUPPORT.tar.gz").read_bytes(),(b/"FULL-SOURCE-SUPPORT.tar.gz").read_bytes())
        r=audit(a/"FULL-SOURCE-SUPPORT.tar.gz.parts.json",x["sha256"],self.pin)
        self.assertEqual(r["regular_member_count"],2)

    def test_invalid_support_pin(self):
        with self.assertRaisesRegex(ValueError,"support identity mismatch"):build(self.source,self.root/"a","0"*64)

    def test_changed_source_pin(self):
        (self.source/"example.txt").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError,"source pin mismatch"):build(self.source,self.root/"a",self.pin)
        self.assertFalse((self.root/"a").exists())

    def test_existing_output(self):
        a=self.root/"a";a.mkdir()
        with self.assertRaisesRegex(ValueError,"already exists"):build(self.source,a,self.pin)

    def test_output_inside_source(self):
        with self.assertRaisesRegex(ValueError,"outside source"):build(self.source,self.source/"a",self.pin)

    def test_symlink_source_member(self):
        path=self.source/"example.txt";path.unlink()
        other=self.root/"other";other.write_bytes(b"test");path.symlink_to(other)
        with self.assertRaisesRegex(ValueError,"symlink"):build(self.source,self.root/"a",self.pin)

if __name__=="__main__":unittest.main()
