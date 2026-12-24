"""Exact deterministic source/core/control compact bundle."""
from pathlib import Path
import json,gzip,hashlib
D=Path('compact');D.mkdir();o=Path('output');wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();sha=lambda b:hashlib.sha256(b).hexdigest()
for k in ('controls.json',):
 raw=(o/k).read_bytes();p=D/(k+'.gz');p.write_bytes(gzip.compress(raw,mtime=0,compresslevel=9));assert gzip.decompress(p.read_bytes())==raw
fixtures={p.name:p.read_bytes().hex() for p in sorted(o.glob('*.hepta'))+sorted(o.glob('*.core.json'))};raw=wire(fixtures);p=D/'fixtures.json.gz';p.write_bytes(gzip.compress(raw,mtime=0,compresslevel=9));assert json.loads(gzip.decompress(p.read_bytes()))==fixtures
