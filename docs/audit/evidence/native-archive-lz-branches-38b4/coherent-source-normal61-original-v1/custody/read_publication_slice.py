"""Read only fixed original data; validate its full pin and physical custody before slicing."""
import base64, hashlib, json, sys
from pathlib import Path
BASE=Path(__file__).resolve().parent
raw=(BASE/'PUBLICATION_INPUTS.json').read_bytes()
def pin(b):
    return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
assert pin(raw)['git_blob']=='8e74eddd3252811144349e6bd816b67b13884fbc'
def physical(s):
    return [getattr(s,k) for k in ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')]
i,offset=map(int,sys.argv[1:])
rows=json.loads(raw)['records']; assert 0<=i<len(rows)
row=rows[i]; p=Path(row['local_path']); before=p.lstat(); data=p.read_bytes(); after=p.lstat()
assert physical(before)==physical(after)==row['physical'] and pin(data)==row['pin']
assert offset>=0 and offset%196608==0 and (offset<len(data) or offset==len(data)==0)
part=data[offset:offset+196608]
print(json.dumps({'record':i,'offset':offset,'chunk_bytes':len(part),'pin':row['pin'],
                  'base64':base64.b64encode(part).decode('ascii')}))
