"""Losslessly compress actual raw projection receipt for compact publication, deterministic gzip."""
from pathlib import Path
import gzip,hashlib,json,sys
src=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir();raw=src.read_bytes();gz=gzip.compress(raw,mtime=0,compresslevel=9);assert gzip.decompress(gz)==raw;p=out/'symbol-controls.json.gz';p.write_bytes(gz);sha=lambda b:hashlib.sha256(b).hexdigest();(out/'manifest.json').write_text(json.dumps({'raw_sha256':sha(raw),'raw_bytes':len(raw),'gzip_sha256':sha(gz),'gzip_bytes':len(gz),'exact_decompression':True},sort_keys=True,indent=2)+'\n')
