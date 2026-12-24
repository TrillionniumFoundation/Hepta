"""Prepare portable exact length-prefixed source corpus from prior receipts."""
import json,struct,sys
from pathlib import Path
prior,raw,dst=map(Path,sys.argv[1:4])
f=json.load(open(prior/'FIXTURES.json')); rows=json.load(open(raw/'REPORT.json'))['actual'];d={r['source']:r['descriptor'] for r in rows}
b=bytearray(struct.pack('<I',len(f)))
for name,z in f.items():
 source=bytes.fromhex(z['source_hex']);b+=struct.pack('<I',len(source))+source+struct.pack('<Q',d[name])
dst.write_bytes(b)
