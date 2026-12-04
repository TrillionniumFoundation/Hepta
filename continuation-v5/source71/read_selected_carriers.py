"""Decode existing CI text evidence; never import or execute member content."""
import base64
import gzip
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys


def read_carriers(paths, output):
    output=Path(output)
    output.mkdir(parents=True,exist_ok=True)
    seen=set()
    results=[]
    for path in paths:
        package=json.loads(Path(path).read_bytes())
        for item in package['selected']:
            name=item['path']
            relative=PurePosixPath(name)
            if name in seen or relative.is_absolute() or '..' in relative.parts:
                raise ValueError('duplicate or unsafe evidence member')
            seen.add(name)
            raw=gzip.decompress(base64.b64decode(item['gzip_base64'],validate=True))
            blob=hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
            if len(raw)!=item['bytes'] or hashlib.sha256(raw).hexdigest()!=item['sha256'] or blob!=item['git_blob']:
                raise ValueError('original member identity differs')
            target=output/name
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(raw)
            if target.read_bytes()!=raw:
                raise ValueError('full data readback differs')
            results.append({k:item[k] for k in ('path','bytes','sha256','git_blob')})
    print(json.dumps({'member_count':len(results),'decoded_bytes':sum(x['bytes'] for x in results),'artifact_content_executed':False,'records':results},sort_keys=True))


if __name__=='__main__':
    read_carriers(sys.argv[2:],sys.argv[1])
