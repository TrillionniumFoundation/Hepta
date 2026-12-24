"""Independent retained native planner/guest fixtures and original ordered expression replay."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
import hashlib,json,struct,sys
from pathlib import Path
D=Path(sys.argv[1]).resolve();sha=lambda b:hashlib.sha256(b).hexdigest()
gen=json.loads((D/'generation.json').read_bytes());act=json.loads((D/'A64_ACTUAL.json').read_bytes())
from custody import SOURCE_HEAD,SOURCE_TREE,SOURCE_SUPPORT
assert gen["source_identity"]=={"head":SOURCE_HEAD,"tree":SOURCE_TREE,"archive_files":7237,"source_files":3733,"support_sha256":SOURCE_SUPPORT}
M=(1<<64)-1;R=(0,1,9,10,11,12,13,14,15);BASE=(0,0x8b000000,0xcb000000,0x9b007c00,0x8a000000,0xaa000000,0xca000000)
def frontier(n,s,row,lo,hi,q):
    op=row&7;a=(row>>3)&127;b=(row>>10)&127;after=lo|(hi<<64)
    if not (33<=n<=64 and 1<=s<=n and row<1<<17 and 1<=op<=6 and max(a,b)<s+1 and after<1<<(s+2) and q<=2):return M
    if q==0:return 0
    out=s+1
    before=((after&~(1<<out))|(1<<a)|(1<<b)) if (after>>out)&1 else after
    return before&M if q==1 else before>>64
def fields(m,upper):
    vals=[(m>>(7*i))&127 for i in range(9)]
    v=[x for x in vals if x!=127]
    return vals if m<1<<63 and all(x<upper for x in v) and len(set(v))==len(v) else None
def step(ctrl,row,m,lo,hi,q):
    if ctrl>=1<<14:return M
    n=ctrl&127;s=(ctrl>>7)&127
    if frontier(n,s,row,lo,hi,0)!=0:return M
    before=frontier(n,s,row,lo,hi,1)|(frontier(n,s,row,lo,hi,2)<<64);after=lo|(hi<<64);v=fields(m,s+1)
    if v is None or any((before>>x)&1 and x not in v for x in range(s+1)):return M
    out=s+1
    if not ((after>>out)&1):return {0:0,256:m}.get(q,M)
    op=row&7;a=(row>>3)&127;b=(row>>10)&127;ia=v.index(a);ib=v.index(b)
    dead=lambda x:not ((after>>x)&1)
    c=[ia] if dead(a) else [ib] if dead(b) else [i for i,w in enumerate(v) if i not in (ia,ib) and (w==127 or dead(w))]
    if not c:return M
    d=c[0];return {0:1,256:(m&~(127<<(7*d)))|(out<<(7*d)),1:BASE[op]|(R[ib]<<16)|(R[ia]<<5)|R[d]}.get(q,M)
def finish(n,ret,m,q):
    v=fields(m,n+2)
    if not 33<=n<=64 or ret>n+1 or v is None or ret not in v:return M
    r=R[v.index(ret)];return ({0:1,1:0xd65f03c0} if r==0 else {0:2,1:0xaa0003e0|(r<<16),2:0xd65f03c0}).get(q,M)
initial=sum(v<<(7*i) for i,v in enumerate((0,1,127,127,127,127,127,127,127)))
def query(row):
    f,a,b,c,d,e,g,want=row
    if f==0:got=frontier(a,b,c,d,e,g)
    elif f==1:assert not any((a,b,c,d,e,g));got=initial
    elif f==2:got=step(a,b,c,d,e,g)
    elif f==3:got=finish(a,b,c,d);assert not any((e,g))
    else:raise AssertionError(f)
    assert got==want
def raw_rows(path,magic,subjects):
    raw=path.read_bytes();assert raw[:8]==magic
    count,ns=struct.unpack_from('<QQ',raw,8);assert ns==subjects and len(raw)==24+64*count
    return list(struct.iter_unpack('<8Q',raw[24:])),sha(raw)
CAP={'Max cpu time':[10,10],'Max address space':[256<<20,256<<20],'Max stack size':[8<<20,8<<20],'Max file size':[16<<20,16<<20],'Max open files':[32,32],'Max core file size':[0,0]}
def gate(r,n):
    assert r['actual_native_calls']==n and r['actual_exit']==0 and r['actual_host_caps']==CAP and r['guest_caps_exact_before_calls']
    assert r['actual_stdout']==f'READY exact guest caps\nPASS rows={n} native_calls={n} full_loaded_text_equal=1 ABI=1\n'
    assert (D/(r['subject']+'.stdout')).read_text()==r['actual_stdout'] and not (D/(r['subject']+'.stderr')).read_bytes()
    link=r['static_link'];assert link['all_nonrelocation_text_bytes_equal'] and link['no_rwx'] and link['nonexec_stack']
    return link
nq=0
assert len(act['planner_reports'])==len(gen['planner_batches'])
for r,g in zip(act['planner_reports'],gen['planner_batches']):
    assert r['subject']==g['name'];rows,digest=raw_rows(D/(g['name']+'.fixture'),b'HIA64PLN',4)
    assert digest==g['fixture_sha256']==r['fixture_sha256'] and len(rows)==g['calls']
    for row in rows:query(row)
    link=gate(r,len(rows));assert sha((D/'planner.a64.o').read_bytes())==link['object_sha256']==gen['planner_a64_object_sha256']
    assert sha((D/'planner.observer').read_bytes())==link['linked_executable_sha256'];nq+=len(rows)
assert nq==gen['native_x64_planner_queries']==act['actual_planner_queries']
def eval_core(ops,ret,a,b):
    v=[a,b]
    for op,x,y in ops:
        X,Y=v[x],v[y];v.append((X+Y if op==1 else X-Y if op==2 else X*Y if op==3 else X&Y if op==4 else X|Y if op==5 else X^Y)&M)
    return v[ret]
nt=0;assert len(act['generated_target_reports'])==len(gen['modules'])
for r,g in zip(act['generated_target_reports'],gen['modules']):
    assert r['subject']==g['name'];start=int(g['name'].rsplit('_',1)[1]);part=gen['actual_cases'][start:start+g['symbols']]
    rows,digest=raw_rows(D/(g['name']+'.fixture'),b'HIA64DAG',len(part));assert digest==g['fixture_sha256']==r['fixture_sha256'] and len(rows)==g['calls']==57*len(part)
    for i,a,b,c,d,e,f,want in rows:
        assert i<len(part) and c==d==e==f==0 and eval_core(part[i]['ops'],part[i]['result'],a,b)==want
    link=gate(r,len(rows));assert sha((D/(g['name']+'.o')).read_bytes())==link['object_sha256']==g['object_sha256']
    assert sha((D/(g['name']+'.observer')).read_bytes())==link['linked_executable_sha256'];nt+=len(rows)
assert nt==gen['accepted']*57==act['actual_generated_subject_ABI_calls']
result={'actual_independent_reference_planner_queries_readback':nq,'actual_independent_reference_target_fixture_rows_readback':nt,'actual_planner_batches':len(act['planner_reports']),'actual_target_modules':len(act['generated_target_reports']),'generation_sha256':sha((D/'generation.json').read_bytes()),'actual_guest_receipt_sha256':sha((D/'A64_ACTUAL.json').read_bytes()),'all_raw_fixture_hashes_and_terminal_reports_exact':True,'source_graphs':gen['source_graphs'],'accepted':gen['accepted'],'pressure_refusals':gen['pressure_refusals'],'physical_execution':False,'production':False}
(D/'READBACK.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps(result,sort_keys=True))
