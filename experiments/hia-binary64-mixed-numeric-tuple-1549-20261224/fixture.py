"""Exact previous mathematical/Rust row custody and finite mixed tuple rows."""
import gzip,json,struct,subprocess,math,importlib.util
from compose import pin,require,git,REV,ORD
def build(core,prior,order_actual,out):
 PP='experiments/hia-binary64-integer-q32-1549-20261224/';ref='a8b1b033f61a272cf51491cd2fec29ad4de48bb1';report_raw=git(core,ref,PP+'PUBLIC_REPORT.json');report=json.loads(report_raw);require(report_raw==(prior/'PUBLIC_REPORT.json').read_bytes(),'exact previous conversion report')
 raw=(prior/'fixture.bin').read_bytes();require(pin(raw)==report['actual_fixture'] and raw[:8]==b'HIA64IQ3','exact previous fixture');nf=struct.unpack_from('<Q',raw,8)[0];forward=raw[16:16+nf*40];off=16+nf*40;nr=struct.unpack_from('<Q',raw,off)[0];reverse=raw[off+8:];require(pin(forward)==report['actual_forward_packed_rows'] and pin(reverse)==report['actual_reverse_packed_rows'] and nf==67208 and nr==126054,'exact prior row groups')
 f=list(struct.iter_unpack('<5Q',forward));r=list(struct.iter_unpack('<7Q',reverse));require(math.gcd(5,nr)==math.gcd(5,nf)==1,'permutation')
 oracle_raw=git(core,ref,PP+'oracle.py');ns={'__name__':'exact_prior_oracle'};exec(compile(oracle_raw,'exact_prior_math_oracle','exec'),ns)
 # independently execute exact prior Rust reference binary and compare
 # complete forward/reverse traces rather than relying solely on stored bytes.
 rust=prior/'rust_reference';require(pin(rust.read_bytes())==report['actual_rust_reference_binary'],'exact Rust reference')
 for g,n in [(f,'forward'),(r,'reverse')]:
  inp=b''.join(struct.pack('<Q',v[0]) for v in g);expected=b''.join(struct.pack('<'+'Q'*(len(g[0])-1),*v[1:]) for v in g)
  res=subprocess.run([str(rust),n],input=inp,capture_output=True,timeout=40);require(res.returncode==0 and res.stdout==expected and report['actual_rust_reference_traces'][n]=={'input':pin(inp),'actual_output':pin(res.stdout),'rows':len(g)},'exact prior Rust trace')
 OP='experiments/hia-binary64-hardware-class-order-1549-20261224/';oraw=gzip.decompress(git(core,ORD,OP+'PUBLIC_REPORT.json.gz'));orep=json.loads(oraw);ob=(order_actual/'order.bin').read_bytes();require(pin(ob)==orep['actual_fixture'],'exact previous class/order fixture')
 ncl=struct.unpack_from('<Q',ob,8)[0];off=16+24*ncl;no=struct.unpack_from('<Q',ob,off)[0];pairs=list(struct.iter_unpack('<3Q',ob[off+8:]));require(len(pairs)==no==orep['actual_rows']['partial_order'],'exact previous order rows')
 classmod=git(core,'452807ef5013df89eccb1672aaa6de34cc153ebb','experiments/hia-binary64-class-order-1549-20261224/qualify_binary64.py');cs={'__name__':'exact_prior_class_oracle'};exec(compile(classmod,'exact_prior_class_oracle','exec'),cs)
 # Re-execute exact independent previous compiler reference class/order.
 import ctypes as C
 rp=order_actual/'rust.so';require(pin(rp.read_bytes())==orep['actual_Rust_reference_binary'],'exact prior Rust class/order reference');rl=C.CDLL(str(rp));cl=rl.ref_classify;cl.argtypes=[C.c_uint64];cl.restype=C.c_uint32;cmp=rl.ref_partial_order;cmp.argtypes=[C.c_uint64,C.c_uint64];cmp.restype=C.c_uint32
 rows=[];counts={}
 def add(a,b,c,d,fu,fq,rus,ruv,ris,riv):
  ca=cs['oracle_class'](c);co=cs['oracle_order'](c,d);require(cl(c)==ca and cmp(c,d)==co,'Rust class/order oracle')
  pack=rus|(ris<<2)|(ca<<4)|(co<<7);rows.append((a,b,c,d,fu,fq,ruv,riv,pack));key=(rus,ris,ca,co);counts[key]=counts.get(key,0)+1
 for i in range(nr):
  fa=f[i%nf];fb=f[(i*5+11)%nf];rc=r[i];rd=r[(i*5+7)%nr]
  add(fa[0],fb[0],rc[0],rd[0],fa[1],fb[4],rc[1],rc[2],rd[5],rd[6])
 # Preserve exact original edge Cartesian corpus and all prior unordered
 # pairs (including random signaling/quiet NaNs); independent mathematical
 # reverse oracle on extra pairs not in the original conversion fixture.
 extra=[p for i,p in enumerate(pairs) if i<2116 or p[2]==3]
 for i,(c,d,co) in enumerate(extra):
  fa=f[i%nf];fb=f[(i*5+11)%nf];rus,ruv=ns['reverse_one'](c,0,False);ris,riv=ns['reverse_one'](d,32,True)
  require(cs['oracle_order'](c,d)==co,'original extra order oracle');add(fa[0],fb[0],c,d,fa[1],fb[4],rus,ruv,ris,riv)
 packed=b''.join(struct.pack('<9Q',*v) for v in rows);out.write_bytes(b'HIAMXF01'+struct.pack('<Q',len(rows))+packed)
 return {'rows':len(rows),'original_conversion_rows':nr,'extra_original_order_rows':len(extra),'packed_rows':pin(packed),'fixture':pin(out.read_bytes()),'exact_previous_conversion_report':pin(report_raw),'exact_previous_conversion_fixture':pin(raw),'exact_previous_Rust_reference_traces':report['actual_rust_reference_traces'],'exact_previous_order_report':pin(oraw),'exact_previous_order_fixture':pin(ob),'actual_Rust_class_order_checks':2*len(rows),'category_counts':{','.join(map(str,k)):v for k,v in sorted(counts.items())}}
