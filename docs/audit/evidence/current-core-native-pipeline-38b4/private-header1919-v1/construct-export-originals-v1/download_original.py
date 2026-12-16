"""Fetch the exact original artifact once; no product execution."""
from pathlib import Path
import hashlib,json,os,shutil,time,urllib.request
ROOT=Path(__file__).resolve().parent
IDENTITY=dict(artifact_id=17027807379,run_id=49852873575,job_id=153616697758,attempt=1,
    bytes=111495575,sha256='4a30feab898b3b38bd45d228c84d85fc8ebd0c3c7331c533ce96219f2a29eb8a')
private=ROOT/'DOWNLOAD_PRIVATE.json';os.chmod(private,0o600)
j=json.loads(private.read_text());assert j['artifact']==IDENTITY['artifact_id']
assert shutil.disk_usage(ROOT).free>IDENTITY['bytes']+128*1024*1024
out=ROOT/'original.zip';partial=ROOT/'original.zip.partial'
assert not out.exists() and not partial.exists()
started=time.monotonic_ns()
result=dict(schema='hepta.audit.exact-original-download.v1',status='RUNNING',
    **IDENTITY,product_execution=False,download_attempts=1)
try:
    sha=hashlib.sha256();git=hashlib.sha1(b'blob '+str(IDENTITY['bytes']).encode()+b'\0')
    size=0
    with urllib.request.urlopen(j['url'],timeout=60) as response, partial.open('xb') as target:
        for body in iter(lambda:response.read(1024*1024),b''):
            size+=len(body)
            assert size<=IDENTITY['bytes']
            sha.update(body);git.update(body);target.write(body)
    assert size==IDENTITY['bytes'] and sha.hexdigest()==IDENTITY['sha256']
    os.replace(partial,out)
    result.update(status='PASS',actual_bytes=size,actual_sha256=sha.hexdigest(),
        git_blob=git.hexdigest(),path=str(out))
except BaseException as error:
    result.update(status='FAIL',error_type=type(error).__name__,
        error_message=str(error).split('?')[0],partial_bytes=partial.stat().st_size if partial.exists() else None)
    raise
finally:
    result['elapsed_ns']=time.monotonic_ns()-started
    (ROOT/'DOWNLOAD_READBACK.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print(json.dumps(result,sort_keys=True))
