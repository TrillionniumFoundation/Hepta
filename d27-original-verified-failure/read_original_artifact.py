"""Read the official D27 artifact as data; no product execution."""
from pathlib import Path
import hashlib
import importlib.util
import json
import struct
import time
import zipfile
import zlib

ROOT=Path(__file__).resolve().parent
ZIP=Path('/tmp/hia-d27-verified-original-a0c846c577cc-v1/original.zip')
SELECTED=ZIP.parent/'selected'
EXPECTED_SHA='4f756a2caef89a88e3f882b932e262493d2a806952a4351165b4b2cd268062f5'


def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}


def main():
    started=time.monotonic_ns()
    spec=importlib.util.spec_from_file_location('strict_original_owner','/workspace/scratch/a0c846c577cc/f27-paired-cold-request-v1/pair_common.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    SELECTED.mkdir(exist_ok=True)
    with ZIP.open('rb') as stream:
        digest=hashlib.file_digest(stream,'sha256').hexdigest()
    assert ZIP.stat().st_size==321079623 and digest==EXPECTED_SHA
    prefix='verified-native-cold.native-cold/'
    names=['verified-source-identity.json',prefix+'00-bootstrap.receipt',prefix+'00-bootstrap.stdout',
           prefix+'00-bootstrap.stderr',prefix+'toolchain/build.receipt',prefix+'toolchain/process-owner.receipt',
           prefix+'toolchain/source.manifest.hiasxm',prefix+'toolchain/toolchain.manifest.hiasxm',
           prefix+'cold/process-owner.receipt',prefix+'cold/master.receipt',prefix+'cold/final-cold.json',
           'verified-native-cold.native-cold.observer/build.json',
           'verified-native-cold.native-cold.observer/native-owner.stdout',
           'verified-native-cold.native-cold.observer/native-owner.stderr',
           'verified-native-cold.native-cold.observer/native-owner.exec.trace']
    with zipfile.ZipFile(ZIP) as z:
        assert len(set(z.namelist()))==len(z.namelist())
        small={}
        for name in names:
            if name not in z.namelist():continue
            raw=z.read(name)
            p=SELECTED/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
            small[name]=pin(raw)
        build=json.loads(z.read('verified-native-cold.native-cold.observer/build.json'))
        identity=json.loads(z.read('verified-source-identity.json'))
        assert identity['source_head']=='631af998eeee403f6cb0e26c9677eb6128e68f72' and identity['source_tree']=='0e2479bbeaeec211c361165ed27c94724b4d3e71'
        assert identity['head_matches_event'] and identity['tracked_worktree_clean']
        owners={name:module.owner(z.read(prefix+name+'/process-owner.receipt')) for name in ('toolchain','cold')}
        report={'schema':'hepta.d27.original-verified-owner-readback.v1','native_executed':False,
                'run_id':47380765488,'job_id':145207934347,'artifact_id':15864686014,
                'zip':{'bytes':ZIP.stat().st_size,'sha256':digest},'source_identity':identity,
                'owners':owners,'observer':build,'selected':small,'whole_cold_qualified':False}
        (ROOT/'owner-readback.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
        print(json.dumps({'owners':owners,'observer':build['calls'],'source_identity':identity}),flush=True)
        rows=[]
        for info in z.infolist():
            assert not info.is_dir()
            h=hashlib.sha256();g=hashlib.sha1(b'blob '+str(info.file_size).encode()+b'\0');crc=0;size=0
            with z.open(info) as stream:
                while True:
                    chunk=stream.read(1048576)
                    if not chunk:break
                    h.update(chunk);g.update(chunk);crc=zlib.crc32(chunk,crc);size+=len(chunk)
            assert size==info.file_size and crc&0xffffffff==info.CRC
            rows.append({'path':info.filename,'bytes':size,'sha256':h.hexdigest(),'git_blob':g.hexdigest(),
                         'original_zip_crc32':info.CRC,'original_zip_external_attr':info.external_attr})
    full={'schema':'hepta.d27.original-verified-all-members-readback.v1','passed':True,'native_executed':False,
          'zip':report['zip'],'members':rows,'member_count':len(rows),'raw_bytes':sum(r['bytes'] for r in rows),
          'all_members_full_crc_sha_git':True,'elapsed_ns':time.monotonic_ns()-started}
    (ROOT/'full-readback.json').write_text(json.dumps(full,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:v for k,v in full.items() if k!='members'}),flush=True)


if __name__=='__main__':main()
