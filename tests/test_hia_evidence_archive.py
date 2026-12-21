"""Real lossless-stage roundtrip and no-retirement failure controls."""
from pathlib import Path
from hashlib import sha256
import json
import os
import random
import stat
import tempfile
import unittest
from unittest.mock import patch
import zipfile
from tools import hia_evidence_archive as archive_tools
from tools.hia_evidence_archive import OWNER, archive_completed_stage,verify_archive,read_retained_evidence

class EvidenceArchiveTests(unittest.TestCase):
    def fresh_stage(self,temporary,payload=b'original\x00evidence'):
        root=Path(temporary)/'new-stage';root.mkdir();(root/OWNER).write_text('fresh')
        (root/'nested').mkdir();(root/'nested/bytes').write_bytes(payload)
        (root/'empty').write_bytes(b'')
        return root,payload

    def assert_originals_preserved(self,root,payload):
        self.assertEqual((root/OWNER).read_text(),'fresh')
        self.assertEqual((root/'nested/bytes').read_bytes(),payload)
        self.assertEqual((root/'empty').read_bytes(),b'')
        self.assertFalse((root/'ARCHIVED.json').exists())

    @staticmethod
    def rewrite_first_byte(path,restore=False):
        info=path.stat()
        with path.open('r+b') as stream:
            original=stream.read(1);stream.seek(0);stream.write(bytes([original[0]^1]));stream.flush()
            if restore:stream.seek(0);stream.write(original);stream.flush()
        os.utime(path,ns=(info.st_atime_ns,info.st_mtime_ns))

    @staticmethod
    def replace_published(temporary,destination,real_link):
        # Preserve bytes, mode, mtime and the expected link count on BOTH inodes.
        # A digest or link-count-only check must not accept this substitution.
        info=destination.stat();replacement=destination.parent/'replacement.zip'
        replacement.write_bytes(destination.read_bytes());replacement.chmod(stat.S_IMODE(info.st_mode))
        os.utime(replacement,ns=(info.st_atime_ns,info.st_mtime_ns));replacement.replace(destination)
        real_link(temporary,destination.parent/'old-inode-alias')
        real_link(destination,destination.parent/'new-inode-alias')

    def test_exact_binary_modes_and_nested_members_replay(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)/'new-stage';root.mkdir();(root/OWNER).write_text('fresh')
            (root/'nested').mkdir();payload=bytes(range(256))*8192
            (root/'nested/image.bin').write_bytes(payload);(root/'nested/image.bin').chmod(0o700)
            (root/'empty').write_bytes(b'')
            with patch('tools.hia_evidence_archive.verify_archive',wraps=verify_archive) as replay:
                result=archive_completed_stage(root,'fresh')
            self.assertEqual(replay.call_count,1)
            manifest=verify_archive(result['archive'])
            self.assertEqual(result['archive_sha256'],sha256(Path(result['archive']).read_bytes()).hexdigest())
            self.assertEqual(result['packed_bytes'],Path(result['archive']).stat().st_size)
            self.assertEqual(Path(result['archive']).stat().st_nlink,1)
            self.assertTrue(result['every_original_byte_verified_before_retirement'])
            self.assertFalse((root/'nested/image.bin').exists())
            with zipfile.ZipFile(result['archive']) as archive:self.assertEqual(archive.read('nested/image.bin'),payload)
            self.assertEqual(manifest['files']['nested/image.bin']['mode'],0o700)
            self.assertEqual(result['files'],3)
            with self.assertRaises((ValueError,FileNotFoundError)):archive_completed_stage(root,'fresh')

    def test_missing_owner_symlink_or_failed_replay_preserves_originals(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)/'new-stage';root.mkdir();original=root/'bytes';original.write_bytes(b'original\x00')
            with self.assertRaises(FileNotFoundError):archive_completed_stage(root,'fresh')
            (root/OWNER).write_text('fresh')
            with patch('tools.hia_evidence_archive.verify_archive',side_effect=ValueError('failed replay')):
                with self.assertRaisesRegex(ValueError,'failed replay'):archive_completed_stage(root,'fresh')
            self.assertEqual(original.read_bytes(),b'original\x00')
            self.assertFalse(root.with_suffix('.zip').exists())
            alias=root/'alias';alias.symlink_to(original)
            with self.assertRaises(ValueError):archive_completed_stage(root,'fresh')
            self.assertEqual(original.read_bytes(),b'original\x00')

    def test_original_and_retired_nested_artifact_have_identical_bytes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)/'stage';root.mkdir();(root/OWNER).write_text('owner')
            path=root/'nested'/'object.o';path.parent.mkdir();payload=bytes(range(256))*17
            path.write_bytes(payload)
            self.assertEqual(read_retained_evidence(path),payload)
            archive_completed_stage(root,'owner')
            self.assertEqual(read_retained_evidence(path),payload)
            self.assertFalse(path.exists())
            with self.assertRaises(FileNotFoundError):read_retained_evidence(root/'not-in-inventory')

    def test_wrong_receipt_or_changed_archive_cannot_substitute_retired_bytes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)/'stage';root.mkdir();(root/OWNER).write_text('owner')
            path=root/'object.o';path.write_bytes(b'actual original object bytes')
            result=archive_completed_stage(root,'owner');receipt=root/'ARCHIVED.json'
            for key,value in [('archive_sha256','0'*64),('manifest_sha256','0'*64),
                    ('archive',str(root.parent/'unrelated.zip')),('raw_paths_available',True),
                    ('every_original_byte_verified_before_retirement',False),('files',0)]:
                changed={**result,key:value};receipt.write_text(json.dumps(changed))
                with self.subTest(field=key),self.assertRaises(ValueError):read_retained_evidence(path)
            receipt.write_text(json.dumps(result))
            archive=Path(result['archive']);archive.write_bytes(archive.read_bytes()+b'changed')
            with self.assertRaisesRegex(ValueError,'archive digest'):read_retained_evidence(path)

    def test_temporary_replacement_during_replay_preserves_originals(self):
        with tempfile.TemporaryDirectory() as temporary:
            root,payload=self.fresh_stage(temporary)
            def replace_after_replay(stream):
                result=verify_archive(stream)
                packed=next(Path(temporary).glob('.hia-archive-*'))
                substitute=Path(temporary)/'replacement.zip'
                substitute.write_bytes(packed.read_bytes());substitute.replace(packed)
                return result
            with patch('tools.hia_evidence_archive.verify_archive',side_effect=replace_after_replay):
                with self.assertRaises(ValueError):archive_completed_stage(root,'fresh')
            self.assert_originals_preserved(root,payload)
            self.assertFalse(root.with_name(root.name+'.zip').exists())

    def test_in_place_rewrite_during_replay_preserves_originals(self):
        with tempfile.TemporaryDirectory() as temporary:
            root,payload=self.fresh_stage(temporary)
            def rewrite_after_replay(stream):
                result=verify_archive(stream)
                self.rewrite_first_byte(next(Path(temporary).glob('.hia-archive-*')))
                return result
            with patch('tools.hia_evidence_archive.verify_archive',side_effect=rewrite_after_replay):
                with self.assertRaises(ValueError):archive_completed_stage(root,'fresh')
            self.assert_originals_preserved(root,payload)

    def test_link_boundary_byte_change_with_restored_mtime_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root,payload=self.fresh_stage(temporary);real_link=os.link
            def rewrite_at_link(source,destination):
                real_link(source,destination);self.rewrite_first_byte(Path(destination))
            with patch('tools.hia_evidence_archive.os.link',side_effect=rewrite_at_link):
                with self.assertRaisesRegex(ValueError,'published archive bytes differ'):
                    archive_completed_stage(root,'fresh')
            self.assert_originals_preserved(root,payload)

    def test_published_replacement_with_same_bytes_and_link_counts_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root,payload=self.fresh_stage(temporary);real_link=os.link
            def replace_at_link(source,destination):
                real_link(source,destination)
                self.replace_published(Path(source),Path(destination),real_link)
            with patch('tools.hia_evidence_archive.os.link',side_effect=replace_at_link):
                with self.assertRaises(ValueError):archive_completed_stage(root,'fresh')
            self.assert_originals_preserved(root,payload)

    def test_published_replacement_after_digest_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root,payload=self.fresh_stage(temporary);real_digest=archive_tools._archive_sha256;calls=0
            def replace_after_digest(*args):
                nonlocal calls
                result=real_digest(*args);calls+=1
                if calls==3:
                    self.replace_published(next(Path(temporary).glob('.hia-archive-*')),
                                           root.with_name(root.name+'.zip'),os.link)
                return result
            with patch('tools.hia_evidence_archive._archive_sha256',side_effect=replace_after_digest):
                with self.assertRaises(ValueError):archive_completed_stage(root,'fresh')
            self.assert_originals_preserved(root,payload)

    def test_mid_hash_rewrites_even_when_bytes_and_mtime_are_restored_are_rejected(self):
        payload=random.Random(17).randbytes(2*1024*1024)
        for target_hash in (1,3):
            for restore in (False,True):
                with self.subTest(hash=target_hash,restored=restore),tempfile.TemporaryDirectory() as temporary:
                    root,_=self.fresh_stage(temporary,payload);real_pread=os.pread;hashes=0
                    def rewrite_mid_hash(descriptor,size,offset):
                        nonlocal hashes
                        result=real_pread(descriptor,size,offset)
                        if offset==0:
                            hashes+=1
                            if hashes==target_hash:
                                self.assertLess(size,os.fstat(descriptor).st_size)
                                packed=(next(Path(temporary).glob('.hia-archive-*')) if target_hash==1
                                        else root.with_name(root.name+'.zip'))
                                self.rewrite_first_byte(packed,restore)
                        return result
                    with patch('tools.hia_evidence_archive.os.pread',side_effect=rewrite_mid_hash):
                        with self.assertRaises(ValueError):archive_completed_stage(root,'fresh')
                    self.assert_originals_preserved(root,payload)

    def test_changed_original_is_detected_before_any_retirement(self):
        with tempfile.TemporaryDirectory() as temporary:
            root,payload=self.fresh_stage(temporary);changed=payload+b' changed'
            def change_original(stream):
                result=verify_archive(stream);(root/'nested/bytes').write_bytes(changed);return result
            with patch('tools.hia_evidence_archive.verify_archive',side_effect=change_original):
                with self.assertRaisesRegex(ValueError,'stage changed before seal'):
                    archive_completed_stage(root,'fresh')
            self.assert_originals_preserved(root,changed)
            self.assertFalse(root.with_name(root.name+'.zip').exists())

    def test_member_bytes_changed_during_zip_write_fail_independent_replay(self):
        with tempfile.TemporaryDirectory() as temporary:
            root,payload=self.fresh_stage(temporary);real_write=zipfile.ZipFile.writestr
            def change_captured_member(archive,member,data,*args,**kwargs):
                if isinstance(member,zipfile.ZipInfo) and member.filename=='nested/bytes':
                    data=bytes([data[0]^1])+data[1:]
                return real_write(archive,member,data,*args,**kwargs)
            with patch('tools.hia_evidence_archive.zipfile.ZipFile.writestr',new=change_captured_member):
                with self.assertRaisesRegex(ValueError,'archive member digest'):
                    archive_completed_stage(root,'fresh')
            self.assert_originals_preserved(root,payload)
            self.assertFalse(root.with_name(root.name+'.zip').exists())

    def test_member_mutation_during_capture_preserves_all_originals(self):
        with tempfile.TemporaryDirectory() as temporary:
            root,payload=self.fresh_stage(temporary);real_read=Path.read_bytes;changed=payload+b' change'
            def change_after_capture(path):
                result=real_read(path)
                if path==root/'nested/bytes':path.write_bytes(changed)
                return result
            with patch('tools.hia_evidence_archive.Path.read_bytes',new=change_after_capture):
                with self.assertRaisesRegex(ValueError,'stage changed while reading'):
                    archive_completed_stage(root,'fresh')
            self.assert_originals_preserved(root,changed)
            self.assertFalse(root.with_name(root.name+'.zip').exists())

    def test_receipt_time_replacement_preserves_originals_and_discards_unsealed_receipt(self):
        with tempfile.TemporaryDirectory() as temporary:
            root,payload=self.fresh_stage(temporary);real_dump=json.dump
            def replace_while_writing_receipt(*args,**kwargs):
                result=real_dump(*args,**kwargs)
                self.replace_published(next(Path(temporary).glob('.hia-archive-*')),
                                       root.with_name(root.name+'.zip'),os.link)
                return result
            with patch('tools.hia_evidence_archive.json.dump',side_effect=replace_while_writing_receipt):
                with self.assertRaises(ValueError):archive_completed_stage(root,'fresh')
            self.assert_originals_preserved(root,payload)


# Frozen whole-member verifier from b8623a0 / 31f331f. Its byte-reading
# behavior is intentionally independent of the new streaming helpers.
_REFERENCE_MANIFEST='HIA_ARCHIVE_MANIFEST.json'
_REFERENCE_MAX_FILES=100000
_REFERENCE_MAX_FILE_BYTES=16*1024*1024
_REFERENCE_MAX_TOTAL_BYTES=512*1024*1024


def _reference_digest(data):
    return sha256(data).hexdigest()


def _reference_verify_archive(path):
    with zipfile.ZipFile(path) as archive:
        names=archive.namelist()
        if len(names)!=len(set(names)) or _REFERENCE_MANIFEST not in names:raise ValueError('archive inventory mismatch')
        if archive.getinfo(_REFERENCE_MANIFEST).file_size>32*1024*1024:raise ValueError('archive manifest capacity')
        manifest=json.loads(archive.read(_REFERENCE_MANIFEST))
        files=manifest['files']
        if len(files)>_REFERENCE_MAX_FILES or set(names)!=(set(files)|{_REFERENCE_MANIFEST}):raise ValueError('archive members mismatch')
        total=0
        for name,row in files.items():
            if Path(name).is_absolute() or '..' in Path(name).parts:raise ValueError('archive member path')
            info=archive.getinfo(name)
            if not 0<=info.file_size<=_REFERENCE_MAX_FILE_BYTES or info.file_size!=row['bytes']:raise ValueError('archive member capacity')
            total+=info.file_size
            if total>_REFERENCE_MAX_TOTAL_BYTES:raise ValueError('archive total capacity')
            if _reference_digest(archive.read(name))!=row['sha256']:raise ValueError('archive member digest')
            if (info.external_attr>>16)&0o777 != row['mode']:raise ValueError('archive member mode')
        if total!=manifest['unpacked_bytes']:raise ValueError('archive total mismatch')
        return manifest


class EvidenceArchiveStreamingTests(unittest.TestCase):
    def fixture_archive(self, temporary, mutate=None):
        path=Path(temporary)/'fixture.zip'
        members={'empty':(b'',0o644),
                 'nested/bytes':(bytes(range(256))*8193+b'end',0o700)}
        manifest={'schema':'hepta.hia.lossless-evidence-archive.v1',
                  'files':{name:{'bytes':len(data),'mode':mode,'sha256':sha256(data).hexdigest()}
                           for name,(data,mode) in members.items()},
                  'unpacked_bytes':sum(len(data) for data,_ in members.values()),
                  'source_directory':str(Path(temporary)/'source'),
                  'native_or_correctness_authority':False}
        if mutate is not None:mutate(manifest)
        with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_STORED) as archive:
            for name,(data,mode) in members.items():
                info=zipfile.ZipInfo(name)
                info.external_attr=(stat.S_IFREG|mode)<<16
                archive.writestr(info,data)
            archive.writestr(_REFERENCE_MANIFEST,json.dumps(manifest,sort_keys=True))
        return path,manifest,members

    def test_incremental_digest_matches_complete_bytes_at_original_capacity(self):
        from io import BytesIO
        chunk_bytes=1024*1024
        for size in (0,1,chunk_bytes-1,chunk_bytes,chunk_bytes+1,16*1024*1024):
            with self.subTest(bytes=size):
                payload=(bytes(range(256))*((size+255)//256))[:size]
                calls=[]
                class BoundedReader(BytesIO):
                    def read(reader, amount=-1):
                        self.assertEqual(amount,chunk_bytes)
                        data=super().read(amount)
                        calls.append((amount,len(data)))
                        return data
                with BoundedReader(payload) as stream:
                    self.assertEqual(archive_tools._stream_sha256(stream),sha256(payload).hexdigest())
                self.assertEqual(calls[-1],(chunk_bytes,0))
                self.assertEqual(sum(size for _,size in calls),len(payload))

    def test_zip_replay_matches_frozen_complete_object_with_bounded_member_reads(self):
        with tempfile.TemporaryDirectory() as temporary:
            path,expected,members=self.fixture_archive(temporary)
            self.assertEqual(_reference_verify_archive(path),expected)
            real_read=zipfile.ZipFile.read
            real_member_read=zipfile.ZipExtFile.read
            calls={name:[] for name in members}
            def manifest_only(archive, name, *args, **kwargs):
                actual=name.filename if isinstance(name,zipfile.ZipInfo) else name
                self.assertEqual(actual,_REFERENCE_MANIFEST)
                return real_read(archive,name,*args,**kwargs)
            def bounded_member_read(stream, amount=-1):
                if stream.name in calls:self.assertEqual(amount,1024*1024)
                data=real_member_read(stream,amount)
                if stream.name in calls:calls[stream.name].append(len(data))
                return data
            with patch.object(zipfile.ZipFile,'read',new=manifest_only), \
                    patch.object(zipfile.ZipExtFile,'read',new=bounded_member_read):
                actual=verify_archive(path)
            self.assertEqual(actual,expected)
            for name,(data,_) in members.items():
                self.assertEqual(calls[name][-1],0)
                self.assertEqual(sum(calls[name]),len(data))

    def test_refusal_order_matches_frozen_whole_member_verifier(self):
        cases=(
            ('capacity',lambda value:value['files']['nested/bytes'].update(bytes=0,sha256='0'*64),
             'archive member capacity'),
            ('digest_before_mode',lambda value:value['files']['nested/bytes'].update(sha256='0'*64,mode=0o600),
             'archive member digest'),
            ('mode',lambda value:value['files']['nested/bytes'].update(mode=0o600),
             'archive member mode'),
            ('total',lambda value:value.update(unpacked_bytes=0),
             'archive total mismatch'),
        )
        for label,mutate,message in cases:
            with self.subTest(case=label),tempfile.TemporaryDirectory() as temporary:
                path,_,_=self.fixture_archive(temporary,mutate)
                for verifier in (_reference_verify_archive,verify_archive):
                    with self.assertRaisesRegex(ValueError,message):verifier(path)

    def test_crc_is_checked_through_eof_before_digest_comparison(self):
        with tempfile.TemporaryDirectory() as temporary:
            path,_,_=self.fixture_archive(temporary,
                lambda value:value['files']['nested/bytes'].update(sha256='0'*64))
            with zipfile.ZipFile(path) as archive:info=archive.getinfo('nested/bytes')
            # This test-owned stored member has no extra field. Alter its last
            # payload byte without changing the stored CRC or manifest.
            offset=info.header_offset+30+len(info.filename.encode('utf-8'))+len(info.extra)+info.file_size-1
            with path.open('r+b') as stream:
                stream.seek(offset);value=stream.read(1)
                stream.seek(offset);stream.write(bytes([value[0]^1]))
            for verifier in (_reference_verify_archive,verify_archive):
                with self.assertRaisesRegex(zipfile.BadZipFile,'CRC'):verifier(path)

    def test_full_stage_receipt_and_members_match_original_bytes_after_streaming_rechecks(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)/'new-stage';root.mkdir();(root/'nested').mkdir()
            members={OWNER:(b'fresh',0o600),'empty':(b'',0o644),
                     'nested/bytes':(bytes(range(256))*8193+b'end',0o700)}
            for name,(data,mode) in members.items():
                (root/name).write_bytes(data);(root/name).chmod(mode)
            expected_manifest={'schema':'hepta.hia.lossless-evidence-archive.v1',
                'files':{name:{'bytes':len(data),'mode':mode,'sha256':sha256(data).hexdigest()}
                         for name,(data,mode) in members.items()},
                'unpacked_bytes':sum(len(data) for data,_ in members.values()),
                'source_directory':str(root),'native_or_correctness_authority':False}
            real_read_bytes=Path.read_bytes;real_stream_digest=archive_tools._stream_sha256
            captures=[];stream_reads=[]
            def record_capture(path):
                if path in {root/name for name in members}:captures.append(path)
                return real_read_bytes(path)
            def record_stream(stream):
                row={'name':str(stream.name),'sizes':[]};stream_reads.append(row)
                class Reader:
                    def read(reader, amount=-1):
                        self.assertEqual(amount,1024*1024)
                        data=stream.read(amount);row['sizes'].append(len(data));return data
                return real_stream_digest(Reader())
            with patch.object(Path,'read_bytes',new=record_capture), \
                    patch.object(archive_tools,'_stream_sha256',new=record_stream):
                result=archive_completed_stage(root,'fresh')
            self.assertEqual(sorted(captures),sorted(root/name for name in members))
            self.assertEqual(len(stream_reads),2*len(members))
            for row in stream_reads:self.assertEqual(row['sizes'][-1],0)
            packed=root.with_name(root.name+'.zip')
            expected_receipt={'schema':'hepta.hia.archived-stage.v1','archive':str(packed),
                'archive_sha256':sha256(packed.read_bytes()).hexdigest(),'files':len(members),
                'unpacked_bytes':expected_manifest['unpacked_bytes'],'packed_bytes':packed.stat().st_size,
                'manifest_sha256':sha256(json.dumps(expected_manifest,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
                'every_original_byte_verified_before_retirement':True,'raw_paths_available':False,
                'recovery':'ZIP member paths relative to original source_directory; replay manifest hashes and modes',
                'qualification_or_production_authority':False}
            self.assertEqual(result,expected_receipt)
            self.assertEqual(json.loads((root/'ARCHIVED.json').read_text()),expected_receipt)
            self.assertEqual(_reference_verify_archive(packed),expected_manifest)
            with zipfile.ZipFile(packed) as archive:
                for name,(data,_) in members.items():self.assertEqual(archive.read(name),data)
            for name in members:self.assertFalse((root/name).exists())

    def test_pre_retirement_stream_failure_preserves_every_original(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)/'new-stage';root.mkdir();(root/'nested').mkdir()
            members={OWNER:b'fresh','empty':b'','nested/bytes':b'original payload'}
            for name,data in members.items():(root/name).write_bytes(data)
            real_stream_digest=archive_tools._stream_sha256
            def fail_original(stream):
                if str(stream.name)==str(root/'nested/bytes'):
                    raise OSError('test-owned source read failure')
                return real_stream_digest(stream)
            with patch.object(archive_tools,'_stream_sha256',new=fail_original):
                with self.assertRaisesRegex(OSError,'test-owned source read failure'):
                    archive_completed_stage(root,'fresh')
            for name,data in members.items():self.assertEqual((root/name).read_bytes(),data)
            self.assertFalse((root/'ARCHIVED.json').exists())
            self.assertFalse(root.with_name(root.name+'.zip').exists())

