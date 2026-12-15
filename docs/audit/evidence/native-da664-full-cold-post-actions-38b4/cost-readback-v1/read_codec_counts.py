"""Pure counts of the original encoded journal tokens; no product execution."""
import collections,hashlib,json,pathlib,struct,time,zipfile
R=pathlib.Path('/tmp/native-da664-resource-read-v1');Z=pathlib.Path('/tmp/native1913-da664-fullcold-originals-49550659308-v3/original.zip');MASK=(1<<64)-1
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def q(b,a=0):return struct.unpack_from('<Q',b,a)[0]
def fp(b):
 v=14695981039346656037;n=len(b)//8*8
 for (x,) in struct.iter_unpack('<Q',memoryview(b)[:n]):v=((v^x)*1099511628211)&MASK
 for x in b[n:]:v=((v^x)*1099511628211)&MASK
 return v
def tokens(b):
 size,payload,mode=struct.unpack_from('<3Q',b,8);assert 1<=size<=65504 and payload==len(b)-32 and mode<=2
 c=collections.Counter(logical_bytes=size,chunks=1);c['mode_'+str(mode)]=1;pos=32;out=0
 if mode==0:assert payload==size;return c
 if mode==1:
  while pos<len(b):
   assert len(b)-pos>=8;t=q(b,pos);amount=t>>1;pos+=8;assert amount>0
   if t&1:
    assert len(b)-pos>=8 and amount<=(size-out)>>3;value=q(b,pos);pos+=8;out+=amount*8
    k='uniform' if value==(value&255)*72340172838076673 else 'nonuniform'
    c['rle_'+k+'_runs']+=1;c['rle_'+k+'_words']+=amount;c['rle_'+k+'_bytes']+=amount*8
    if k=='nonuniform':c['rle_nonuniform_words_after_seed']+=amount-1;c['rle_nonuniform_doubling_copies']+=(amount-1).bit_length()
   else:assert amount<=len(b)-pos and amount<=size-out;pos+=amount;out+=amount;c['rle_literal_bytes']+=amount
 else:
  assert b[:8]==b'HIAQAZ02'
  while pos<len(b):
   assert len(b)-pos>=3;t=b[pos];amount=b[pos+1]|b[pos+2]<<8;pos+=3;assert amount>0
   if t==0:assert amount<=len(b)-pos and amount<=size-out;pos+=amount;c['lz_literal_bytes']+=amount;c['lz_literal_tokens']+=1
   else:
    assert t==1 and amount>=8 and len(b)-pos>=2;distance=b[pos]|b[pos+1]<<8;pos+=2
    assert distance and distance<=out and amount<=size-out;c['lz_match_bytes']+=amount;c['lz_match_tokens']+=1
   out+=amount
 assert pos==len(b) and out==size
 return c
def one(raw):
 at=0;cache=[None]*8192;loc={};c=collections.Counter();unique=collections.Counter()
 while at<len(raw):
  assert len(raw)-at>=33;size,payload,mode=struct.unpack_from('<3Q',raw,at+8);assert 1<=size<=65504
  if raw[at:at+8]==b'HIAQAZ03':
   assert payload==8 and mode==3 and len(raw)-at>=40;prior=q(raw,at+32);assert prior<at and at-prior>=64
   assert raw[prior:prior+8] in (b'HIAQAZ01',b'HIAQAZ02');encoded=q(raw,prior+16)+32;assert 64<=encoded<=65536 and encoded<=at-prior
   body=raw[prior:prior+encoded];h=fp(body);assert cache[h&8191]==(h,prior,encoded) and q(body,8)==size
   stats=loc[prior];c['backrefs']+=1;advance=40
  else:
   assert raw[at:at+8] in (b'HIAQAZ01',b'HIAQAZ02') and 1<=payload<=65504;advance=32+payload;assert advance<=len(raw)-at
   body=raw[at:at+advance];stats=tokens(body);unique.update(stats)
   if advance>=64:
    h=fp(body);old=cache[h&8191]
    if old:loc.pop(old[1],None)
    cache[h&8191]=(h,at,advance);loc[at]=stats
  c.update(stats);at+=advance
 return {'physical_bytes':at,'expanded_token_counts':dict(c),'physical_nonreference_counts':dict(unique)}
start=time.monotonic();rows=[];result={'passed':False,'product_execution':False,'failure_qualification_unchanged':True}
try:
 with zipfile.ZipFile(Z) as z:
  for n in sorted(n for n in z.namelist() if n.startswith('chain/cold/qualification/') and n.endswith('/evidence.hiaqj')):
   b=z.read(n);r=one(b)|{'phase':n.split('/')[-2],'journal':pin(b)};rows.append(r);print(r['phase'],r['expanded_token_counts'].get('rle_nonuniform_bytes',0),flush=True)
 assert len(rows)==26;result.update(passed=True,rows=rows,seconds=time.monotonic()-start)
finally:
 raw=(json.dumps(result,indent=2,sort_keys=True)+'\n').encode();(R/'CODEC_COUNTS.json').write_bytes(raw);print(json.dumps({'result':pin(raw),'passed':result['passed'],'seconds':time.monotonic()-start}))
