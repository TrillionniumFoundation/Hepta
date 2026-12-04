"""Restore the recorded complete raw packet from canonical, pinned Git carriers."""
from pathlib import Path
import base64, hashlib, json

ROOT=Path(__file__).absolute().parent
index=json.loads((ROOT/'recovered-carrier-index.json').read_bytes())
parts=[]
assert len(index['carriers'])==13
for number,row in enumerate(index['carriers']):
    assert row['part']==number
    value=(ROOT/'carriers'/Path(row['path']).name).read_bytes()
    assert len(value)==row['bytes']
    assert hashlib.sha1(b'blob '+str(len(value)).encode()+b'\0'+value).hexdigest()==row['sha']
    assert value.endswith(b'\n') and value.count(b'\n')==1
    decoded=base64.b64decode(value[:-1],validate=True)
    assert base64.b64encode(decoded)+b'\n'==value
    parts.append(decoded)
packet=b''.join(parts)
assert len(packet)==index['transport_bytes']==6750603
assert hashlib.sha256(packet).hexdigest()==index['transport_sha256']
target=ROOT/'all-original-members.tar.zst'
if target.exists():
    assert target.read_bytes()==packet
else:
    with target.open('xb') as output:output.write(packet)
print('ALL13_GIT_CARRIERS_COMPLETE_RAW_PACKET_MATCH')
