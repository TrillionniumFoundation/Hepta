"""Independent full stream verification of the fixed A1 data packet."""
from pathlib import Path
import argparse
import gzip
import hashlib
import json
import tarfile
import time

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    parser.add_argument('report',type=Path)
    args=parser.parse_args();started=time.monotonic_ns()
    index=json.loads((args.directory/'INDEX.json').read_bytes())
    packet=args.directory/'profiles-original-plans-and-trace.tar.gz'
    assert pin(packet.read_bytes())==index['packet']
    expected={row['path']:row for row in index['members']}
    assert len(expected)==index['member_count']==96
    seen={}
    with gzip.open(packet,'rb') as gz:
        with tarfile.open(fileobj=gz,mode='r|') as tar:
            for member in tar:
                assert member.isfile() and member.name in expected and member.name not in seen
                assert member.mode==0o600 and member.uid==member.gid==member.mtime==0
                with tar.extractfile(member) as stream:raw=stream.read()
                actual=pin(raw);assert actual=={k:expected[member.name][k] for k in actual}
                seen[member.name]=actual
        while trailing:=gz.read(1048576):assert not any(trailing)
    assert set(seen)==set(expected)
    report={'schema':'hepta.A1.profile-packet-independent-full-read.v1','packet':index['packet'],
            'members':len(seen),'raw_bytes':sum(x['bytes'] for x in seen.values()),
            'all_member_full_SHA_Git_equal':True,'complete_compressed_stream_read':True,'members_and_readers':seen,
            'raw_encoded_phase_journals_included':False,'native_executed':False,
            'prior_original_failure_reclassified':False,'elapsed_ns':time.monotonic_ns()-started}
    raw=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
    with args.report.open('xb') as f:f.write(raw)
    print(json.dumps({'passed':True,'report':pin(raw),'members':len(seen),'raw_bytes':report['raw_bytes'],
                      'elapsed_ns':report['elapsed_ns'],'native_executed':False},sort_keys=True),flush=True)

if __name__=='__main__':main()
