"""Every exact prior scalar FMA row independently appears in each lane."""
import gzip,json,math,struct,subprocess
from decode import pin,require
def build(core,prior,out,git):
 ref='46c60c95702f0605181da25d89a682e0da592b7c';pp='experiments/hia-binary64-fma-pure-bits-1549-20261224/'
 repraw=gzip.decompress(git(core,'show',ref+':'+pp+'PUBLIC_REPORT.json.gz'));r=json.loads(repraw);require(repraw==gzip.decompress((prior/'PUBLIC_REPORT.json.gz').read_bytes()),'exact previous pure report');raw=(prior/'fma.bin').read_bytes();require(pin(raw)==r['actual_fixture'] and raw[:8]==b'HIA64FMA','exact previous full fixture');n=struct.unpack_from('<Q',raw,8)[0];packed=raw[16:];require(n==197526 and pin(packed)==r['actual_packed_rows'],'exact original fused rows');rows=list(struct.iter_unpack('<4Q',packed))
 inp=b''.join(struct.pack('<3Q',*v[:3]) for v in rows);w=b''.join(struct.pack('<Q',v[3]) for v in rows);require(pin(inp)==r['actual_reference_input'] and pin(w)==r['actual_Rust_and_CXX_output'],'exact previous traces')
 for name,key in [('rust_reference','actual_Rust_reference'),('cxx_reference','actual_CXX_reference')]:
  exe=prior/name;require(pin(exe.read_bytes())==r[key],'exact previous fused reference');res=subprocess.run([str(exe)],input=inp,capture_output=True,timeout=40);require(res.returncode==0 and res.stdout==w,'actual independent previous reference replay')
 require(math.gcd(n,5)==1,'permutation');pairs=[]
 def add(a,b):pairs.append((*a[:3],*b[:3],a[3],b[3]))
 for i,a in enumerate(rows):add(a,rows[(5*i+137)%n])
 # Hold one known finite fused witness or one sNaN/canonical-special
 # triple fixed while varying the opposite prior input lane, then swap.
 fixed0=rows[0];fixed1=next(v for v in rows if v[3]==0x7ff8000000000000)
 for i in range(0,n,max(1,n//1024)):
  a=rows[i]
  for fixed in (fixed0,fixed1):add(fixed,a);add(a,fixed)
 data=b''.join(struct.pack('<8Q',*p) for p in pairs);out.write_bytes(b'HIAFMA2X'+struct.pack('<Q',len(pairs))+data)
 return {'prior_report':pin(repraw),'prior_fixture':pin(raw),'previous_scalar_rows':n,'all_original_rows_per_lane':n,'additional_fixed_opposite_lane_controls':len(pairs)-n,'pairs':len(pairs),'fixture':pin(out.read_bytes()),'packed_rows':pin(data),'exact_Rust_CXX_previous_trace':pin(w),'independent_prior_fused_vs_separate':r['actual_fused_distinct_from_separate']}
