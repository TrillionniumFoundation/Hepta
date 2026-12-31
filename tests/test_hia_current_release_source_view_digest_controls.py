"""Fresh-read and bounded digest reuse controls; no native qualification."""
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('source_view_digest_controls',ROOT/'tools/hia_current_release_source_view.py')
v=importlib.util.module_from_spec(spec);sys.modules[spec.name]=v;spec.loader.exec_module(v)

class FreshReadDigestControls(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='source-view-digest-')
        self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.path=self.root/'source';self.raw=b'complete current source bytes\n'*64
        self.path.write_bytes(self.raw);self.path.chmod(0o600)
        self.pool=v._VerifiedDigests()
        patch=mock.patch.object(v,'_verified_digests',self.pool);patch.start();self.addCleanup(patch.stop)
    def observe_reads(self):
        real_read=os.read;totals={'bytes':0,'calls':0}
        def read(fd,count):
            raw=real_read(fd,count);totals['bytes']+=len(raw);totals['calls']+=1;return raw
        return totals,mock.patch.object(v.os,'read',side_effect=read)
    def test_warm_read_and_closure_still_read_complete_bytes(self):
        expected=v.pin(self.raw,self.path);c=v.Capture();totals,reads=self.observe_reads()
        with reads,mock.patch.object(v,'digest',wraps=v.digest) as hashes:
            first=c.read(self.path);second=c.pinned(expected);c.close()
        self.assertEqual((first,second),(self.raw,self.raw));self.assertIsNot(first,second)
        self.assertEqual(totals['bytes'],3*len(self.raw));self.assertEqual(totals['calls'],6)
        self.assertEqual(hashes.call_count,1)
        self.assertEqual(set(c.records[str(self.path)]['physical']),set(v.FIELDS))
    def test_shared_witness_requires_another_complete_read(self):
        totals,reads=self.observe_reads()
        with reads,mock.patch.object(v,'digest',wraps=v.digest) as hashes:
            first=v.Capture().read(self.path);second=v.Capture().read(self.path)
        self.assertEqual(totals['bytes'],2*len(self.raw));self.assertIsNot(first,second)
        self.assertEqual(hashes.call_count,1)
    def test_directory_map_reuses_only_its_validated_fresh_pin(self):
        second=self.root/'second';second.write_bytes(b'another source');second.chmod(0o600)
        c=v.Capture();totals,reads=self.observe_reads()
        with reads,mock.patch.object(v,'digest',wraps=v.digest) as hashes:
            observed=v.directory_map(self.root,c);c.close()
        self.assertEqual(hashes.call_count,2)
        self.assertEqual(totals['bytes'],2*(len(self.raw)+len(b'another source')))
        for row in observed['files'].values():
            self.assertEqual(row,c.records[row['path']])
    def test_changed_bytes_with_identical_observed_metadata_are_rejected(self):
        identity=v.physical(self.path.stat());c=v.Capture()
        with mock.patch.object(v,'physical',return_value=identity),mock.patch.object(v,'digest',wraps=v.digest) as hashes:
            c.read(self.path);self.path.write_bytes(b'X'+self.raw[1:])
            with self.assertRaises(ValueError):c.read(self.path)
        self.assertEqual(hashes.call_count,2)
    def test_each_native9_field_prevents_digest_reuse(self):
        original=v.physical(self.path.stat())
        for name in v.FIELDS:
            with self.subTest(field=name):
                v._verified_digests=v._VerifiedDigests();c=v.Capture()
                with mock.patch.object(v,'digest',wraps=v.digest) as hashes:
                    c.read(self.path)
                    changed={**original,name:original[name]+1}
                    with mock.patch.object(v,'physical',return_value=changed):
                        with self.assertRaises(ValueError):c.read(self.path)
                self.assertEqual(hashes.call_count,2)
    def test_warm_witness_cannot_replace_an_explicit_pin(self):
        c=v.Capture();c.read(self.path);wrong={**v.pin(self.raw,self.path),'sha256':'0'*64}
        with self.assertRaises(ValueError):v.Capture().pinned(wrong)
    def test_failed_first_pin_is_not_retained_as_verified(self):
        wrong={**v.pin(self.raw,self.path),'sha256':'0'*64}
        with mock.patch.object(v,'digest',wraps=v.digest) as hashes:
            with self.assertRaises(ValueError):v.Capture().pinned(wrong)
            self.assertEqual(self.pool._held,{})
            v.Capture().read(self.path)
        self.assertEqual(hashes.call_count,2)
    def test_payload_budget_falls_back_to_hashing_without_skipping_reads(self):
        v._verified_digests=v._VerifiedDigests(max_bytes=len(self.raw)-1)
        c=v.Capture();totals,reads=self.observe_reads()
        with reads,mock.patch.object(v,'digest',wraps=v.digest) as hashes:
            c.read(self.path);c.read(self.path);c.close()
        self.assertEqual(hashes.call_count,3);self.assertEqual(totals['bytes'],3*len(self.raw))
        self.assertEqual(v._verified_digests._bytes,0);self.assertEqual(v._verified_digests._held,{})
    def test_entry_budget_bounds_empty_file_witnesses(self):
        v._verified_digests=v._VerifiedDigests(max_bytes=0,max_entries=2)
        with mock.patch.object(v,'digest',wraps=v.digest) as hashes:
            for i in range(3):
                p=self.root/('empty-'+str(i));p.write_bytes(b'');p.chmod(0o600)
                c=v.Capture();c.read(p);c.close()
        self.assertEqual(len(v._verified_digests._held),2)
        self.assertEqual(v._verified_digests._bytes,0);self.assertEqual(hashes.call_count,4)
    def test_warm_witness_does_not_widen_a_later_size_bound(self):
        v.Capture().read(self.path)
        with self.assertRaises(ValueError):v.Capture().read(self.path,limit=len(self.raw)-1)
    def test_same_bytes_new_inode_still_fail_after_digest_reuse(self):
        c=v.Capture();c.read(self.path);c.read(self.path)
        replacement=self.root/'replacement';replacement.write_bytes(self.raw);replacement.chmod(0o600)
        replacement.replace(self.path)
        with self.assertRaises(ValueError):c.close()
    def test_fork_reset_discards_parent_witnesses(self):
        c=v.Capture();c.read(self.path);self.assertTrue(self.pool._held)
        self.pool.after_fork()
        self.assertEqual(self.pool._held,{});self.assertEqual(self.pool._bytes,0)
        with mock.patch.object(v,'digest',wraps=v.digest) as hashes:
            self.assertEqual(c.read(self.path),self.raw)
        self.assertEqual(hashes.call_count,1)

if __name__=='__main__':unittest.main()
