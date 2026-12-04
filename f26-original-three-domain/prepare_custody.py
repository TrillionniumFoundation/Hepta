"""Package only fully read F26 logs, selected raw bytes, and data readers."""
from pathlib import Path
import base64
import gzip
import hashlib
import io
import json
import re
import tarfile
import urllib.parse

ROOT=Path(__file__).resolve().parent
OUT=Path('/tmp/hia-f26-original-selected-custody-a0c846c577cc-v1')
OUT.mkdir(exist_ok=True)
PREFIX='f26-original-three-domain'


def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}


def dump(value):
    return (json.dumps(value,indent=2,sort_keys=True)+'\n').encode()


def main():
    excluded={'CUSTODY.json','upload-manifest.json','fresh-readback.json'}
    files=[p for p in sorted(ROOT.rglob('*')) if p.is_file() and p.name not in excluded]
    assert not any('private' in str(p.relative_to(ROOT)).lower() for p in files)
    entries=[]
    target=OUT/'complete-selected-raw-and-readers.tar.gz'
    with target.open('wb') as f:
        with gzip.GzipFile(filename='',mode='wb',fileobj=f,mtime=0,compresslevel=9) as gz:
            with tarfile.open(fileobj=gz,mode='w|',format=tarfile.PAX_FORMAT) as archive:
                for path in files:
                    relative=path.relative_to(ROOT).as_posix()
                    raw=path.read_bytes()
                    for value in re.findall(rb'https?://[^\s\"\'<>]+',raw):
                        url=urllib.parse.urlsplit(value.decode('ascii',errors='ignore'))
                        assert not (url.hostname or '').endswith('blob.core.windows.net')
                        assert 'sig=' not in url.query
                    info=tarfile.TarInfo(relative)
                    info.size=len(raw);info.mode=0o644;info.mtime=0
                    archive.addfile(info,io.BytesIO(raw))
                    entries.append({'path':relative,**pin(raw)})
    packet=target.read_bytes()
    observed=[]
    with tarfile.open(fileobj=io.BytesIO(packet),mode='r:gz') as archive:
        for member in archive:
            assert member.isfile()
            raw=archive.extractfile(member).read()
            observed.append({'path':member.name,**pin(raw)})
    assert observed==entries
    carriers=[]
    for number,start in enumerate(range(0,len(packet),524288)):
        raw=packet[start:start+524288]
        encoded=base64.b64encode(raw)+b'\n'
        name=f'carriers/part-{number:04d}.base64'
        path=OUT/name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(encoded)
        carriers.append({'number':number,'path':name,'raw_offset':start,
                         'raw':pin(raw),'encoded':pin(encoded),'local_path':str(path)})
    comparison=json.loads((ROOT/'complete-selected-comparison.json').read_bytes())
    index={'schema':'hepta.f26-original-selected-complete-custody.v1',
           'source_head':comparison['source_head'],
           'parent_data_commit':'def630c6cc95e83fd5d0a7026bf2adae3f21f5d6',
           'packet':pin(packet),'compression':'gzip','container':'tar',
           'all_raw_members':entries,'raw_member_count':len(entries),
           'raw_bytes':sum(row['bytes'] for row in entries),
           'carriers':[{k:v for k,v in row.items() if k!='local_path'} for row in carriers],
           'all_packet_members_first_full_read_verified':True,
           'native_or_artifact_executed':False,
           'official_original_zip_containers_in_packet':False,
           'official_zip_full_sha_and_central_inventory_verified':True,
           'unselected_original_zip_members_decompressed':False,
           'complete_selected_original_member_count':sum(row['complete_selected_count'] for row in comparison['domains'].values()),
           'complete_job_logs':3,
           'raw_original_selected_bytes_complete_crc_sha_git_verified':True,
           'scope':'Original Formal PASS and native/verified cold FAIL remain separate facts; no performance gain or whole native job success claimed.'}
    (ROOT/'CUSTODY.json').write_bytes(dump(index))
    standalone=['CUSTODY.json','complete-selected-comparison.json','owner-comparison.json',
                'decode_cold_receipts.py','finalize_original_comparison.py','prepare_custody.py']
    uploads=[{'path':PREFIX+'/'+name,'local_path':str(ROOT/name),**pin((ROOT/name).read_bytes())}
             for name in standalone]
    uploads.extend({'path':PREFIX+'/'+row['path'],'local_path':row['local_path'],**row['encoded']}
                   for row in carriers)
    (ROOT/'upload-manifest.json').write_bytes(dump(uploads))
    print(json.dumps({'packet':pin(packet),'members':len(entries),
                      'raw_bytes':index['raw_bytes'],'carriers':len(carriers),
                      'uploads':len(uploads),'index':pin((ROOT/'CUSTODY.json').read_bytes())},sort_keys=True))


if __name__=='__main__':
    main()
