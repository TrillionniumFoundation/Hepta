"""Frozen transport/control cases; no runtime evaluation or native compiler calls."""
import base64,gzip,json,struct,hashlib,sys
from pathlib import Path
from generate import MAGIC,OUT,FOLD
Q=lambda *v:struct.pack('<'+'Q'*len(v),*v)
H=lambda b:hashlib.sha256(b).hexdigest()
enc=lambda b:base64.b64encode(b).decode()
rows=[]
def add(name,p,e=None,status=None,ocap=None,wcap=32):
 if status is None:status=len(e)
 if ocap is None:ocap=(len(e)+17 if e is not None else 1024)
 rows.append(dict(name=name,packet=enc(p),expected=enc(e or b''),status=status,output_cap=ocap,workspace_cap=wcap))
def mutate(p,off,v):
 return p[:off]+Q(v)+p[off+8:]
def mk(types,slotmeta,rs,refs,nt,choices,opmeta,np=0):
 nr,ns=len(rs),len(types)
 f=Q(FOLD,np,nr,ns,len(refs),nt,0,0)+Q(*types)+b''.join(Q(*x) for x in rs)+Q(*refs)
 r=Q(FOLD,nr,ns,nt)+b''.join(Q(*x) for x in choices)+Q(*range(ns+1))
 return Q(MAGIC,1,1,1,len(f),len(r),nr,ns)+f+r+b''.join(Q(*x) for x in slotmeta)+b''.join(Q(*x) for x in opmeta)
empty=mk([],[],[],[],0,[],[])
empty_out=Q(OUT,1,1,1,0,0,0,0)
assert len(empty)==168
add('empty-minimum',empty,empty_out)
add('empty-zero-workspace',empty,empty_out,wcap=0)
add('empty-max-workspace',empty,empty_out,wcap=4096)
add('empty-exact-output',empty,empty_out,ocap=64)
# Two constant raw records; native receipt retains first and drops second.
p=mk([4,4],[(2048,1),(1,1)],[(1,4,1,1,19,0,0),(1,4,2,1,21,0,0)],[1],1,[(0,0),(3,21)],[(1,2,1,19),(1,2,1,21)])
e=Q(OUT,1,1,1,2,1,1,0)+Q(1,1,2048,1,0,2,1,19)+Q(2048,1)
add('keep-drop-max-label-term',p,e)
rpos=64+struct.unpack_from('<Q',p,32)[0];spos=rpos+struct.unpack_from('<Q',p,40)[0];mpos=spos+32
rbase=128+16;refbase=rbase+112
# Independently chosen receipt literal value (not calculated, and not semantic proof).
q=mutate(mutate(p,rpos+32,1),rpos+40,2**64-1)
add('literal-receipt-u64-max',q,Q(OUT,1,1,1,2,1,1,0)+Q(1,1,2048,1,0,2,1,2**64-1)+Q(2048,1))
# Typed parameter+one bool result outside fold's integer tags.
bp=mk([0,0],[(3,5),(4,5)],[(0,0,2,1,0,0,2)],[1,1,2],1,[(0,0)],[(24,0,0,0)],np=1)
be=Q(OUT,1,1,1,1,1,1,0)+Q(1,24,4,5,2,0,0,0)+Q(3,5,3,5,4,5)
add('bool-tag-zero-repeated-arg',bp,be)
for name,off,v in [
 ('magic',0,0),('version',8,2),('function0',16,0),('function127',16,127),('block0',24,0),('block257',24,257),
 ('frame-min',32,63),('frame-max',32,131137),('frame-overflow',32,2**64-1),('result-min',40,39),('result-max',40,24617),('result-overflow',40,2**64-1),('rows1025',48,1025),('slots1025',56,1025),
 ('fold-magic',64,0),('fold-params17',72,17),('fold-rowcount',80,0),('fold-slotcount',88,0),('fold-refcount',96,8193),('fold-termcount',104,65),('fold-reserved0',112,1),('fold-reserved1',120,1),
 ('result-magic',rpos,0),('result-rowcount',rpos+8,0),('result-slotcount',rpos+16,0),('result-termcount',rpos+24,0),
 ('duplicate-action-unsupported',rpos+32,2),('unknown-action',rpos+32,4),('keep-nonzero',rpos+40,1),
 ('alias-zero',rpos+64,1),('alias-first-zero',rpos+72,0),('nonidentity-alias-unsupported',rpos+80,1),
 ('label0',spos,0),('label2049',spos,2049),('type0',spos+8,0),('type8',spos+8,8),('type-mismatch',spos+8,2),('duplicate-label',spos+16,2048),
 ('opcode0',mpos,0),('opcode-unobserved',mpos,2),('attr-id',mpos+8,3),('attr-kind',mpos+16,3),('attr-value',mpos+24,20),
 ('row-kind',rbase,2),('row-tag',rbase+8,0),('row-outslot',rbase+16,2),('row-outcount',rbase+24,0),('row-value',rbase+32,20),('row-refstart',rbase+40,1),('row-refcount',rbase+48,17),
 ('term-slot0',refbase,0),('term-future',refbase,3)]:
 add(name,mutate(p,off,v),status=4294967295)
for n in [0,1,63,64,127,167,len(p)-1]:
 add('truncated-'+str(n),p[:n],status=4294967295)
add('trailing-byte',p+b'\x00',status=4294967295)
add('input-overcap',p+b'\0'*(262145-len(p)),status=4294967295)
add('output-overcap',p,status=4294967295,ocap=262145)
add('workspace-overcap',p,status=4294967295,wcap=4097)
add('output-short-zero',p,status=4294967294,ocap=0)
add('output-short-one',p,status=4294967294,ocap=len(e)-1)
add('output-exact',p,e,ocap=len(e))
b_rpos=64+struct.unpack_from('<Q',bp,32)[0]
add('nonfoldable-action-literal',mutate(bp,b_rpos+32,1),status=4294967295)
add('nonfoldable-action-dead',mutate(bp,b_rpos+32,3),status=4294967295)
b_rbase=128+16;b_refbase=b_rbase+56
add('future-argument',mutate(bp,b_refbase,2),status=4294967295)
add('zero-argument',mutate(bp,b_refbase,0),status=4294967295)
for t,tag,maxval in [(3,3,4294967295),(4,1,255)]:
 # Original typed const input is deliberately narrow u64; use integer cast.
 ip=mk([4,tag],[(1,1),(2,t)],[(2,tag,2,1,0,0,1)],[1,2],1,[(1,maxval)],[(26,1,3,1)],np=1)
 ie=Q(OUT,1,1,1,1,1,1,0)+Q(1,1,2,t,0,2,1,maxval)+Q(2,t)
 add('literal-max-type-'+str(t),ip,ie)
 ipos=64+struct.unpack_from('<Q',ip,32)[0]
 add('literal-overflow-type-'+str(t),mutate(ip,ipos+40,maxval+1),status=4294967295)
raw=json.dumps({'schema':'HIAFMR01-frozen-synthetic-control-v1','rows':rows},sort_keys=True,separators=(',',':')).encode()
z=gzip.compress(raw,mtime=0);Path(sys.argv[1]).write_bytes(z)
print(json.dumps({'rows':len(rows),'positive':sum(r['status']<4294967294 for r in rows),'refusal':sum(r['status']>=4294967294 for r in rows),'raw_sha256':H(raw),'gzip_sha256':H(z),'gzip_bytes':len(z)},sort_keys=True))
