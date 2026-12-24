"""Actual current B3 pure author liveness; original full verifier and source."""
import argparse,ctypes,gzip,inspect,json,random,re,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import *
from generate_liveness import generate
B3='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD='2dc1f9c63613afbaec21dbb18c008bc94c93a324e754cbf1a4086b9d4533631b'
SOURCE='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
def write(p,raw):
    with p.open('xb') as f:f.write(raw)
def jw(p,x):write(p,(json.dumps(x,indent=2,sort_keys=True)+'\n').encode())
def complete(x):
    return x.get('status')=='OWNED_PROCESS_COMPLETED' and x.get('returncode')==0 and x['cleanup']['complete'] and x['cleanup']['observed_echild']
def capture(a):
    from tools.qualify_hia_hcl2_experimental import capture
    r=capture(a.compiler,a.cold)
    need(sha(r[0])==B3 and sha(r[1])==COLD,'exact current fully admitted #1953 B3 and cold')
    need(sha((a.root/'examples/hia_bootstrap/selfhost.hepta').read_bytes())==SOURCE,'exact original author source')
    need(sha((a.root/'tools/generate_hia_selfhost.py').read_bytes())=='46ec42b4a400628d05f3058c2826a3cfa77f5a20ab66f74025584a1b07f1c5ce','exact original generator unchanged')
    return r
def native(entry,raw,output,work):
    guard=bytes(range(32));initial=(raw,output,work)
    b=[ctypes.create_string_buffer(guard+x+guard) for x in initial]
    p=[ctypes.addressof(x)+len(guard) for x in b]
    result=int(entry(p[0],len(raw),p[1],len(output),p[2],len(work)))
    actual=[bytes(x.raw[:-1]) for x in b]
    need(all(x[:32]==guard and x[-32:]==guard for x in actual),'actual native buffer guards')
    x,y,z=(x[32:-32] for x in actual);need(x==raw,'actual immutable native source')
    return result,y,z
def vm(program,raw,output,work):
    from hepta.hia_program_runtime import _Machine,_Owner,_View,HIAProgramTrap
    m=_Machine(program,1_000_000,16*LIMIT,None,256)
    roots=[_Owner(-1,bytearray(raw)),_Owner(-2,bytearray(output)),_Owner(-3,bytearray(work))]
    f=next(x for x in program.as_dict()['functions'] if x['name']=='f0')
    result=m.invoke(f,[_View(roots[0],False),_View(roots[1],True),_View(roots[2],True)])
    need(len(result)==1 and not m.owners and not m.chains and m.loans_started==m.loans_ended,'actual VM returned/resource balance')
    need(bytes(roots[0].data)==raw,'VM immutable source')
    return result[0],bytes(roots[1].data),bytes(roots[2].data)
def fixtures():
    yield 'zero',pack([],[],[]),True
    yield 'unrooted-cycle',pack([(1,0)]*3,[],[(0,1),(1,2),(2,0)]),True
    yield 'rooted-cycle',pack([(1,0)]*3,[(1,1)],[(0,1),(1,2),(2,0)]),True
    yield 'all-types',pack([(t,0) for t in range(1,17)],[],[]),True
    yield 'all-entry',pack([(t,1) for t in range(1,17)],[],[]),True
    yield 'all-use-kinds',pack([(1,0)]*8,[(1,1),(2,2),(3,3),(3,3)],[(1,4),(2,5),(3,6),(6,7)]),True
    yield 'diamond-duplicate-self',pack([(1,0)]*5,[(0,1)],[(0,0),(0,1),(0,1),(0,2),(1,3),(2,3),(3,3),(3,4)]),True
    yield 'disconnected-loop',pack([(1,0)]*5,[(0,2)],[(0,1),(1,0),(2,3),(3,4),(4,2)]),True
    rng=random.Random(93824)
    for i in range(64):
        n=rng.randrange(1,25);slots=[(rng.randrange(1,17),rng.randrange(0,6)==0) for _ in range(n)]
        uses=[(rng.randrange(n),rng.randrange(1,4)) for _ in range(rng.randrange(0,20))]
        arcs=sorted((rng.randrange(n),rng.randrange(n)) for _ in range(rng.randrange(0,80)))
        yield 'random-'+str(i),pack(slots,uses,arcs),i<16
    yield 'max-slot-chain',pack([(1,0)]*MAX_SLOTS,[(0,1)],[(i,i+1) for i in range(MAX_SLOTS-1)]),False
    yield 'max-use-count',pack([(1,0)]*4,[(i%4,i%3+1) for i in range(MAX_USES)],[]),False
    yield 'max-arc-count',pack([(1,0)]*4,[(0,1)],sorted((i%4,(i+1)%4) for i in range(MAX_ARCS))),False
def broken(raw):
    def setword(at,value):
        x=bytearray(raw);struct.pack_into('<Q',x,at,value);return bytes(x)
    for name,at,value in [('magic',0,0),('version',8,2),('slots-cap',16,MAX_SLOTS+1),('uses-cap',24,MAX_USES+1),('arcs-cap',32,MAX_ARCS+1),('type-zero',40,0),('type-high',40,17),('entry-bad',48,2)]:
        yield name,setword(at,value)
    n,u,m=struct.unpack_from('<QQQ',raw,16);us=40+n*16;es=us+u*16
    for name,at,value in [('bad-use-slot',us,n),('bad-use-kind-zero',us+8,0),('bad-use-kind-high',us+8,4),('bad-arc-source',es,n),('bad-arc-dest',es+8,n),('unsorted-arc',es, n-1)]:
        yield name,setword(at,value)
    for k in (0,8,39,len(raw)-1):yield 'truncate-'+str(k),raw[:k]
    yield 'trailing',raw+b'x'
    yield 'source-above-cap',b'\x00'*(LIMIT+1)
def child(a):
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    from tools import generate_hia_selfhost as original
    from tools.qualify_hia_selfhost import compile_stage
    from tools.qualify_hia_hcl2_experimental import preserved,cold_target
    selection=capture(a)
    out=a.output/'candidate';out.mkdir(mode=0o700)
    from prove_model import prove
    jw(out/'model-proof.json',prove())
    generate(a.root,out/'generation-a');generate(a.root,out/'generation-b')
    src=(out/'generation-a/author_liveness_worklist.hepta').read_bytes()
    need(src==(out/'generation-b/author_liveness_worklist.hepta').read_bytes(),'two actual author reproductions exact')
    need((out/'generation-a/generation.json').read_bytes()==(out/'generation-b/generation.json').read_bytes(),'generation receipts exact')
    image_path,compile_receipt=compile_stage(out,'native-author-liveness-worklist',a.compiler,src)
    image=image_path.read_bytes();program=assemble_program(src)
    rows=[];records={};real=[];stats={'slots':0,'uses':0,'arcs':0,'live':0,'max_slots':0,'max_uses':0,'max_arcs':0}
    def run_case(entry,name,raw,cap,work,run_vm=False):
        initial=b'\xa5'*cap;scratch=b'\x6b'*work
        code,expected=reference(raw,cap,work)
        exp_output=initial if expected is None else expected+initial[len(expected):]
        exp_work=scratch if expected is None else workspace_reference(raw,work)
        got=native(entry,raw,initial,scratch)
        need(got==(code,exp_output,exp_work),(name,'actual native/reference mismatch',code,got[0]))
        if run_vm:need(vm(program,raw,initial,scratch)==got,(name,'actual VM/native mismatch'))
        rows.append({'name':name,'source_sha256':sha(raw),'source_bytes':len(raw),'output_sha256':sha(got[1]),'workspace_sha256':sha(got[2]),'output_capacity':cap,'workspace_capacity':work,'status_u32':code,'actual_native':True,'actual_VM':run_vm,'output_unchanged':got[1]==initial,'workspace_unchanged':got[2]==scratch})
        # Lossless compact records; retain actual source/output/workspace bytes.
        records[name]={'source':raw.hex(),'output':got[1].hex(),'workspace':got[2].hex()}
        return got[1][:code] if expected is not None else None
    uncompacted,names=original.document(compact=False)
    old_compact=original.compact_authoring_cfg(uncompacted)
    old_final=original.fold_authoring_constants(old_compact)
    frozen=(a.root/'examples/hia_bootstrap/selfhost.hepta').read_bytes()
    need(render_assembly(old_final).encode()==frozen,'original complete author generator reproduces frozen source')
    with cold_target(image,sha(image)) as entry:
        def supplied_native_keep(function):
            raw,binding=build(function);n,u,m=struct.unpack_from('<QQQ',raw,16)
            result=run_case(entry,'author-'+function['name'],raw,32+n+17,(2*n+1)*8+24)
            need(result is not None,'exact current verified author graph within explicit native domain')
            keep=native_keep(function,binding,result)
            need(keep==original_keep(function),'native actual live mask differs from independent original author fixed point')
            live=sum(len(v) for v in keep.values()); real.append({'function':function['name'],'slots':n,'uses':u,'arcs':m,'live':live,'binding_sha256':sha(json.dumps(binding,separators=(',',':')).encode()),'result_sha256':sha(result)})
            for k,v in [('slots',n),('uses',u),('arcs',m),('live',live)]:stats[k]+=v
            for k,v in [('max_slots',n),('max_uses',u),('max_arcs',m)]:stats[k]=max(stats[k],v)
            return keep
        text=inspect.getsource(original.compact_authoring_cfg)
        start=text.index("        blocks = {b['id']: b for b in function['blocks']}")
        end=text.index("        for block in function['blocks']:\n            for edge in edges(block):\n                edge['args'] =",start)
        selected=text[:start]+'        keep = supplied_native_keep(function)\n'+text[end:]
        write(out/'explicit-selected-author-function.py',selected.encode())
        ns=dict(original.__dict__);ns['supplied_native_keep']=supplied_native_keep
        exec(compile(selected,'<explicit-selected-native-liveness-author>','exec'),ns)
        actual_compact=ns['compact_authoring_cfg'](uncompacted)
        need([x['function'] for x in real]==[f['name'] for f in uncompacted['functions']],'every original author function actually processed in exact original order')
        need(actual_compact==old_compact,'entire exact Core compact output differs before fold')
        final=original.fold_authoring_constants(actual_compact)
        need(final==old_final and render_assembly(final).encode()==frozen,'native liveness full original author source differs')
        write(out/'native-selected-full-source.hepta',render_assembly(final).encode())
        for name,raw,run_vm in fixtures():
            n=struct.unpack_from('<Q',raw,16)[0]
            need(run_case(entry,name,raw,32+n+7,(2*n+1)*8+16,run_vm) is not None,'valid pure graph')
        seed=pack([(1,0)]*4,[(0,1)],[(0,1),(1,2),(2,3)])
        for name,raw in broken(seed):
            need(run_case(entry,'invalid-'+name,raw,64,128,len(raw)<1000) is None and rows[-1]['status_u32']==INVALID and rows[-1]['output_unchanged'] and rows[-1]['workspace_unchanged'],'transactional malformed refusal')
        for name,cap,work in [('zero-output',0,128),('short-output',35,128),('zero-workspace',64,0),('short-workspace',64,71),('oversize-output',LIMIT+1,128),('oversize-workspace',64,LIMIT+1)]:
            need(run_case(entry,'capacity-'+name,seed,cap,work,cap<1000 and work<1000) is None and rows[-1]['status_u32']==NO_SPACE and rows[-1]['output_unchanged'] and rows[-1]['workspace_unchanged'],'transactional cap refusal')
    preserved(selection,a.compiler,a.cold)
    raw=json.dumps(records,sort_keys=True,separators=(',',':')).encode();z=gzip.compress(raw,mtime=0);need(gzip.decompress(z)==raw,'lossless raw evidence')
    write(out/'actual-records.json.gz',z)
    jw(out/'qualification.json',{'status':'SCOPED_CURRENT_NATIVE_AUTHOR_LIVENESS_PASS','authority':'DENY_ALL','base_commit':'ab331cc2189cd0e0a201eeab8cc0508f0ffe2586','cold_sha256':sha(selection[1]),'compiler_sha256':B3,'source_sha256':sha(src),'native_image_sha256':sha(image),'compile_receipt':compile_receipt,'full_original_frozen_source_sha256':sha(frozen),'full_current_author_source_equal':True,'all_original_verifier_calls_retained':True,'actual_native_author_functions':len(real),'author_functions':real,'author_graph_stats':stats,'native_calls':len(rows),'actual_VM_calls':sum(x['actual_VM'] for x in rows),'invalid_refusals':sum(x['status_u32']==INVALID for x in rows),'capacity_refusals':sum(x['status_u32']==NO_SPACE for x in rows),'rows':rows,'raw_evidence_sha256':sha(raw),'gzip_sha256':sha(z),'host_residual':'Original source author builds typed Core and independently verifies before and after, frames exact direct syntactic use/parameter/edge transfer records, reads actual native live mask, compares independent original fixed point, applies exact original keep vectors and forwarding-cycle compaction/fold. Native owns root discovery and least fixed-point worklist only.','default_changed':False,'candidate_cold_qualified':False})
def main():
    p=argparse.ArgumentParser()
    for k in ('root','compiler','cold','output'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--child',action='store_true');a=p.parse_args()
    for k in ('root','compiler','cold','output'):setattr(a,k,getattr(a,k).resolve())
    sys.path.insert(0,str(a.root))
    if a.child:child(a);return
    from tools.hia_selfhost_process_owner import run_owned
    capture(a);a.output.mkdir(mode=0o700);tmp=a.output/'tmp';tmp.mkdir(mode=0o700)
    cmd=[sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'--child']
    for k in ('root','compiler','cold','output'):cmd.extend(['--'+k,str(getattr(a,k))])
    env={'PATH':'/usr/bin:/bin','HOME':str(tmp),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONDONTWRITEBYTECODE':'1'}
    owner=run_owned(cmd,cwd=a.output,env=env,stdout_path=a.output/'stdout.log',stderr_path=a.output/'stderr.log',receipt_path=a.output/'process-owner.json',qualification_seconds=180,cleanup_seconds=3)
    report=a.output/'candidate/qualification.json'
    jw(a.output/'qualification.json',{'status':'SCOPED_CURRENT_NATIVE_AUTHOR_LIVENESS_PASS' if complete(owner) and report.is_file() else 'REFUSED_OR_INCOMPLETE','owner':owner,'report_sha256':sha(report.read_bytes()) if report.is_file() else None,'authority':'DENY_ALL'})
    need(complete(owner) and report.is_file(),'actual scoped owner failed; preserve original refusal')
if __name__=='__main__':main()
