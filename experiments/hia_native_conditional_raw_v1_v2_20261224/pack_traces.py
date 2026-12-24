"""Losslessly split raw native trace roster into individually gzip-framed compact files."""
from pathlib import Path
import hashlib,json,gzip,sys
H=Path(sys.argv[1]);dest=Path(sys.argv[2]);dest.mkdir(exist_ok=True);sha=lambda b:hashlib.sha256(b).hexdigest();wire=lambda x:json.dumps(x,sort_keys=False,separators=(',',':')).encode();raw=gzip.decompress(H.read_bytes());data=json.loads(raw);chunks=[];restored={}
for k,rows in sorted(data.items()):
 restored[k]=[];a=0
 while a<len(rows):
  b=min(len(rows),a+3000)
  while True:
   plain=wire(rows[a:b]);gz=gzip.compress(plain,mtime=0,compresslevel=9)
   if len(gz)<=180000:break
   assert b>a+1;b=a+(b-a)//2
  name=f'{k}-{a:04d}-{b:04d}.json.gz';(dest/name).write_bytes(gz);decoded=json.loads(gzip.decompress((dest/name).read_bytes()));assert decoded==rows[a:b];restored[k].extend(decoded);chunks.append({'key':k,'path':name,'first':a,'end':b,'raw_bytes':len(plain),'raw_sha256':sha(plain),'gzip_bytes':len(gz),'gzip_sha256':sha(gz)});a=b
assert wire(restored)==raw
(dest/'manifest.json').write_text(json.dumps({'original_raw_bytes':len(raw),'original_raw_sha256':sha(raw),'original_gzip_sha256':sha(H.read_bytes()),'chunks':chunks,'exact_reconstruction':True},sort_keys=True,indent=2)+'\n')
print('chunks',len(chunks),'combined bytes',sum(x['gzip_bytes'] for x in chunks),'exact original raw',sha(raw))
