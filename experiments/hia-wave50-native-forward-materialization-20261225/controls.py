"""Frozen exact controls, selected bounded materialization only, no semantic choice."""
import base64,gzip,hashlib,json,struct,sys
from pathlib import Path
from generate import MAGIC,OUT,FWD
Q=lambda *x:struct.pack('<'+'Q'*len(x),*x);H=lambda b:hashlib.sha256(b).hexdigest();enc=lambda b:base64.b64encode(b).decode()
controls=[]
def add(name,p,e=None,status=None,oc=None,wc=32):
 if status is None:status=len(e)
 if oc is None:oc=len(e)+17 if e is not None else 2048
 controls.append(dict(name=name,packet=enc(p),expected=enc(e or b''),status=status,output_cap=oc,workspace_cap=wc))
def mutate(p,o,v):return p[:o]+Q(v)+p[o+8:]
def edge(src,dst,args):return (src,dst,len(args),*args,*([0]*(16-len(args))))
def pack(blocks,old,new,mask,slots,entry=0):
 n=len(blocks)
 f=Q(FWD,n,len(old),entry,0,0,0,0)+b''.join(Q(*b) for b in blocks)+b''.join(Q(*e) for e in old)
 r=Q(FWD,n,len(old),sum(1-x for x in mask))+Q(*mask)+b''.join(Q(*e) for e in new)
 meta=[];typed=[]
 for bid,vs in slots:
  meta.append(Q(bid,len(typed),len(vs)));typed.extend(Q(*v) for v in vs)
 return Q(MAGIC,1,1,len(f),len(r),n,len(typed),0)+f+r+b''.join(meta)+b''.join(typed)
p0=pack([(0,0,0,0,0,0)],[],[],[1],[(256,[])])
e0=Q(OUT,1,1,1,1,0,256,0)+Q(256,0)
assert len(p0)==240
add('minimal-empty-one-block',p0,e0)
add('exact-output',p0,e0,oc=len(e0))
add('zero-workspace',p0,e0,wc=0)
add('max-workspace',p0,e0,wc=4096)
# Entry branch two distinct arms to removable empty jump b1 and retained b2.
# Native upstream already chose b1→b2; this leaf only relays selected replacement, preserving native ordered arm vectors.
blocks=[(2,2,0,2,0,2),(1,1,0,1,2,1),(2,2,0,0,3,0)]
old=[edge(0,1,[1]),edge(0,2,[2,1]),edge(1,2,[1,1])]
new=[edge(0,2,[1,1]),old[1],old[2]]
mask=[1,0,1];slots=[(21,[(2048,1),(2,1)]),(5,[(7,1)]),(9,[(8,1),(9,1)])]
p=pack(blocks,old,new,mask,slots)
e=Q(OUT,1,1,3,2,2,21,0)+Q(21,2)+Q(1,9,2,2048,1,2048,1)+Q(2,9,2,2,1,2048,1)+Q(9,0)
add('removed-target-two-arms-repeat-vector',p,e)
# Inactive source result record is intentionally ignored as original apply.
fsize=struct.unpack_from('<Q',p,24)[0];rsize=struct.unpack_from('<Q',p,32)[0];ro=64+fsize;rr=ro+32+24;fo=128+48*3;mo=ro+rsize;so=mo+24*3
add('inactive-source-ignored-original-domain',mutate(p,rr+304,2**64-1),e)
# Two active blocks with a real original self-edge (not a removable candidate).
ps=pack([(1,1,0,1,0,1)], [edge(0,0,[1])],[edge(0,0,[1])],[1],[(1,[(1,5)])])
es=Q(OUT,1,1,1,1,1,1,0)+Q(1,1)+Q(1,1,1,1,5)
add('active-self-edge-unchanged',ps,es)
# Boundary width of 16 repeated typed args in fixed existing interface.
pw=pack([(1,1,0,1,0,1),(16,16,0,0,1,0)],[edge(0,1,[1]*16)],[edge(0,1,[1]*16)],[1,1],[(1,[(1,7)]),(2,[(i+1,7) for i in range(16)])])
ew=Q(OUT,1,1,2,2,1,1,0)+Q(1,1)+Q(1,2,16)+Q(*([1,7]*16))+Q(2,0)
add('max-edge-arity-repeated-mutbuf-types',pw,ew)
for name,off,v in [
 ('magic',0,0),('version',8,2),('function-zero',16,0),('function127',16,127),('frame-small',24,111),('frame-large',24,90177),('frame-overflow',24,2**64-1),('result-small',32,39),('result-large',32,79905),('result-overflow',32,2**64-1),('blocks-zero',40,0),('blocks257',40,257),('slots8193',48,8193),('reserved',56,1),
 ('fwd-magic',64,0),('fwd-blocks',72,0),('fwd-edges513',80,513),('fwd-entry-oob',88,3),('fwd-reserved',96,1),('fwd-reserved2',104,1),('fwd-reserved3',112,1),('fwd-reserved4',120,1),
 ('block-param17',128,17),('block-slots2049',136,2049),('block-ops8193',144,8193),('block-kind3',152,3),('block-start',160,1),('block-edge-count',168,1),
 ('removed-op-nonzero',128+48+16,1),('removed-kind',128+48+24,0),
 ('original-source',fo,1),('original-target',fo+8,3),('original-argc',fo+16,17),('original-arg-zero',fo+24,0),('original-arg-future',fo+24,3),('original-padding',fo+32,1),('removed-self-edge',fo+304+8,1),
 ('result-magic',ro,0),('result-blocks',ro+8,0),('result-edges',ro+16,0),('result-removed',ro+24,0),('result-removed-oob',ro+24,4),('entry-inactive',ro+32,0),('mask-invalid',ro+40,2),
 ('new-source',rr,1),('new-target-oob',rr+8,3),('new-target-removed',rr+8,1),('new-argc',rr+16,1),('new-arg-zero',rr+24,0),('new-arg-future',rr+24,3),('new-padding',rr+40,1),
 ('active-target-unaltered-guard',rr+152+24,1),
 ('block-label0',mo,0),('block-label257',mo,257),('block-slot-offset',mo+8,1),('block-slot-count',mo+16,1),('block-duplicate-label',mo+24,21),
 ('raw-slot-label0',so,0),('raw-slot-label2049',so,2049),('raw-slot-type0',so+8,0),('raw-slot-type8',so+8,8),('raw-slot-duplicate',so+16,2048),
 ('wrong-target-parameter-type',so+48+8,2)
 ]:add(name,mutate(p,off,v),status=4294967295)
for size in (0,1,63,64,239,len(p)-1):add('truncated-'+str(size),p[:size],status=4294967295)
add('trailing',p+b'0',status=4294967295)
add('input-overcap',p+b'\0'*(524289-len(p)),status=4294967295)
add('output-overcap',p,status=4294967295,oc=262145)
add('workspace-overcap',p,status=4294967295,wc=4097)
add('output-short-zero',p,status=4294967294,oc=0)
add('output-short-one',p,status=4294967294,oc=len(e)-1)
add('output-exact-with-edge',p,e,oc=len(e))
raw=json.dumps({'schema':'HIAFWM01-frozen-controls-v1','rows':controls},sort_keys=True,separators=(',',':')).encode();z=gzip.compress(raw,mtime=0);Path(sys.argv[1]).write_bytes(z)
print(json.dumps({'rows':len(controls),'positive':sum(r['status']<4294967294 for r in controls),'refusal':sum(r['status']>=4294967294 for r in controls),'raw_sha256':H(raw),'gzip_sha256':H(z),'gzip_bytes':len(z)},sort_keys=True))
