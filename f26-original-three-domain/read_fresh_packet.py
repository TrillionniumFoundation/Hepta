"""Re-read all raw members from full Git-fetched ASCII carriers."""
import base64
import hashlib
import io
import json
from pathlib import Path
import tarfile

ROOT=Path(__file__).resolve().parent
OUT=Path('/tmp/hia-f26-original-selected-custody-a0c846c577cc-v1')


def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}


def main():
    index=json.loads((ROOT/'CUSTODY.json').read_bytes())
    chunks=[]
    for row in index['carriers']:
        encoded=(OUT/f"fresh-part-{row['number']:04d}.base64").read_bytes()
        assert pin(encoded)==row['encoded']
        assert encoded.endswith(b'\n') and b'\n' not in encoded[:-1]
        raw=base64.b64decode(encoded[:-1],validate=True)
        assert pin(raw)==row['raw']
        assert sum(map(len,chunks))==row['raw_offset']
        chunks.append(raw)
    packet=b''.join(chunks)
    assert pin(packet)==index['packet']
    observed=[]
    with tarfile.open(fileobj=io.BytesIO(packet),mode='r:gz') as archive:
        for member in archive:
            assert member.isfile() and not member.name.startswith('/')
            raw=archive.extractfile(member).read()
            observed.append({'path':member.name,**pin(raw)})
    assert observed==index['all_raw_members']
    assert len(observed)==index['raw_member_count']
    assert sum(row['bytes'] for row in observed)==index['raw_bytes']
    report={'schema':'hepta.f26-original-selected-full-git-fresh-packet-read.v1',
            'completed':True,'fresh_carriers':len(chunks),'packet':pin(packet),
            'all_raw_members':observed,'raw_member_count':len(observed),
            'raw_bytes':sum(row['bytes'] for row in observed),
            'original_index':pin((ROOT/'CUSTODY.json').read_bytes()),
            'reader':pin(Path(__file__).read_bytes()),
            'complete_raw_member_sha_and_git_equal':True,
            'artifact_executed':False,'original_zip_containers_preserved_here':False,
            'unselected_original_zip_member_raw_complete_claimed':False}
    result=(json.dumps(report,indent=2,sort_keys=True)+'\n').encode()
    (ROOT/'fresh-readback.json').write_bytes(result)
    print(json.dumps({'completed':True,'members':len(observed),'raw_bytes':report['raw_bytes'],
                      'report':pin(result),'reader':report['reader']},sort_keys=True))


if __name__=='__main__':
    main()
