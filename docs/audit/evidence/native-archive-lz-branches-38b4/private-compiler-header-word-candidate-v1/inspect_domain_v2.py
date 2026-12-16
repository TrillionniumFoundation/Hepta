"""Read the exact compiler author source and audit only private workspace propagation."""
from pathlib import Path
import ast,collections,hashlib,json,os,sys,time
ROOT=Path(__file__).resolve().parent.parent
HERE=Path(__file__).resolve().parent
SOURCE=ROOT/'render-source'
OFFSETS=(0,8,24,40,56,80,88,96,104,112,120,136,224,240,248)

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def snap(p):
    s=p.lstat();assert p.is_file() and not p.is_symlink()
    return {'pin':pin(p.read_bytes()),'physical':[getattr(s,k) for k in ('st_dev','st_ino','st_mode','st_nlink','st_size','st_mtime_ns','st_ctime_ns')]}
def save(name,data):
    with (HERE/name).open('xb') as f:f.write(data)
def main():
    start=time.monotonic_ns();sys.dont_write_bytecode=True
    expected=json.loads((ROOT/'RENDER_DEPENDENCIES.json').read_bytes())['files']
    paths=[SOURCE/r['path'] for r in expected]
    before={str(p.relative_to(SOURCE)):snap(p) for p in paths}
    for row in expected:assert before[row['path']]['pin']=={k:row[k] for k in ('bytes','sha256','git_blob')}
    assert not any(k.startswith('HEPTA_HIA_') for k in os.environ)
    events=[]
    def audit(event,args):
        if event in ('subprocess.Popen','os.system','os.exec','os.posix_spawn'):
            events.append(event);raise RuntimeError('private source inspection prohibits product execution')
    sys.addaudithook(audit);sys.path.insert(0,str(SOURCE))
    result={'schema':'hepta.private-state-source-domain-inspection.v1','native_calls':0,'vm_calls':0,
            'source_head':'1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0','default_changed':False,
            'budget_equivalence_claimed':False,'formal_theorem_checker_executed':False,'author_calls_in_this_reader':0,'source_program_origin':'retained output of first rejected static-domain observation; no re-execution','first_observation_assumption_corrected':'eight names-table state_get32 calls are outside the 15-slot replacement loop; two declared slots have no current reads'}
    try:
        raw=(HERE/'ORIGINAL_SOURCE.py.txt').read_bytes()
        assert pin(raw)['git_blob']=='2262c014646b20267206418d4835a09c8c0da197' and len(raw)==111838
        text=raw.decode()
        nodes=ast.parse(text).body
        assert all(isinstance(n,ast.FunctionDef) for n in nodes)
        functions={n.name:n for n in nodes};assert len(functions)==len(nodes) and nodes[0].name=='compile'
        calls={name:[n for n in ast.walk(fn) if isinstance(n,ast.Call)] for name,fn in functions.items()}
        direct={name:{n.func.id for n in items if isinstance(n.func,ast.Name) and n.func.id in functions} for name,items in calls.items()}
        reach={'compile'}
        while True:
            nxt=reach|{n for p in reach for n in direct[p]}
            if nxt==reach:break
            reach=nxt
        ancestors={'state_get32'}
        while True:
            nxt=ancestors|{name for name,targets in direct.items() if targets&ancestors}
            if nxt==ancestors:break
            ancestors=nxt
        reachable_ancestors=ancestors&reach
        rows=[];excluded=[]
        for name,items in calls.items():
            for call in items:
                if isinstance(call.func,ast.Name) and call.func.id=='state_get32':
                    assert len(call.args)==2 and not call.keywords
                    assert isinstance(call.args[0],ast.Name) and call.args[0].id=='w'
                    if (isinstance(call.args[1],ast.Constant) and type(call.args[1].value)is int
                            and call.args[1].value in OFFSETS):
                        rows.append({'caller':name,'line':call.lineno,'offset':call.args[1].value,
                                     'source':ast.get_source_segment(text,call),'reachable_from_compile':name in reach})
                    else:
                        excluded.append({'caller':name,'line':call.lineno,'offset':ast.get_source_segment(text,call.args[1]),
                                         'source':ast.get_source_segment(text,call),'reachable_from_compile':name in reach})
        assert {r['offset'] for r in rows}==set(OFFSETS)-{104,136}
        assert len(rows)==179 and len(excluded)==8
        forwarding=[]
        for caller in reach:
            for call in calls[caller]:
                if not isinstance(call.func,ast.Name) or call.func.id not in reachable_ancestors:continue
                callee=functions[call.func.id]
                formals=[a.arg for a in callee.args.args];assert 'w'in formals
                w_at=formals.index('w')
                assert len(call.args)==len(formals) and not call.keywords
                assert isinstance(call.args[w_at],ast.Name) and call.args[w_at].id=='w'
                assert 'w'in [a.arg for a in functions[caller].args.args]
                forwarding.append({'caller':caller,'callee':callee.name,'line':call.lineno,'workspace_argument':w_at,'source':ast.get_source_segment(text,call)})
        rebound=[]
        for name in reachable_ancestors:
            fn=functions[name]
            wparam=next(a for a in fn.args.args if a.arg=='w')
            assert isinstance(wparam.annotation,ast.Name) and wparam.annotation.id=='mutbuf'
            for n in ast.walk(fn):
                if isinstance(n,ast.Name) and n.id=='w' and isinstance(n.ctx,ast.Store):
                    rebound.append({'function':name,'line':n.lineno})
        assert not rebound
        entry=functions['compile']
        prefix=entry.body[:3]
        assert isinstance(prefix[0],ast.Assign) and ast.dump(prefix[0].value)=='Constant(value=0)'
        assert isinstance(prefix[1],ast.Assign) and len(prefix[1].targets)==1 and isinstance(prefix[1].targets[0],ast.Name) and prefix[1].targets[0].id=='n'
        assert ast.dump(prefix[1].value)==ast.dump(ast.parse('length(w)',mode='eval').body)
        guard=prefix[2]
        assert isinstance(guard,ast.If) and ast.dump(guard.test)==ast.dump(ast.parse('n < 1048576',mode='eval').body)
        assert len(guard.body)==1 and isinstance(guard.body[0],ast.Return) and isinstance(guard.body[0].value,ast.Constant) and guard.body[0].value.value==4294967294 and not guard.orelse
        get32=functions['state_get32']
        assert len(get32.body)==5 and isinstance(get32.body[-1],ast.Return)
        reader=ast.get_source_segment(text,get32)
        mask=(1<<32)-1
        identity={'old':'b0 | (b1 << 8) | (b2 << 16) | (b3 << 24)',
                  'candidate':'(sum(bi << (8*i) for i=0..7)) & 0xffffffff',
                  'byte_domain':'each bi is an integer in [0,255]',
                  'reason':'terms i>=4 are multiples of 2^32; lower four disjoint byte lanes have no carry',
                  'requires_high_four_bytes_zero':False}
        result.update({'status':'PRIVATE_SOURCE_WORKSPACE_DOMAIN_READBACK_PASS','author':before['tools/generate_hia_selfhost.py']['pin'],
            'source_program':pin(raw),'functions':len(nodes),'reachable_functions':len(reach),
            'all_private_read_sites':rows,'excluded_calls_preserved_in_candidate':excluded,'read_site_count':len(rows),'offset_counts':dict(collections.Counter(r['offset'] for r in rows)),
            'private_work_ancestors':sorted(reachable_ancestors),'complete_workspace_forwarding':forwarding,
            'workspace_reassignments':rebound,'entry_guard_source':ast.get_source_segment(text,guard),
            'entry_workspace_minimum':1048576,'largest_read_extent_exclusive':max(OFFSETS)+8,
            'private_read_function_source':reader,'private_read_function_pin':pin(reader.encode()),
            'word_mask_identity':identity,
            'memory_contract':'valid HIA borrowed workspace descriptor; stable bytes for a helper call; external foreign memory races and invalid descriptors are outside this source inspection',
            'candidate_design':'Keep original state_get32 full bytes; add one private masked-word helper and redirect only the complete fixed-offset read set under an opt-in author flag. Do not change generic get/put/short-view behavior.',
            'native_capacity_not_yet_checked':True})
    finally:
        after={str(p.relative_to(SOURCE)):snap(p) for p in paths}
        result['all_source_bytes_and_physical_identity_unchanged']=before==after
        result['source_before']=before;result['source_after']=after
        result['forbidden_process_events']=events
        result['observed_project_python']=sorted({str(Path(m.__file__).relative_to(SOURCE)) for m in list(sys.modules.values())
            if getattr(m,'__file__',None) and str(Path(m.__file__)).startswith(str(SOURCE)+'/')})
        assert set(result['observed_project_python'])<={r['path'] for r in expected}
        assert before==after and not events
        result['elapsed_ns']=time.monotonic_ns()-start
        save('DOMAIN_READBACK_v2.json',(json.dumps(result,sort_keys=True,indent=2)+'\n').encode())
        print(json.dumps({k:v for k,v in result.items() if k not in ('source_before','source_after','observed_project_python','all_private_read_sites','complete_workspace_forwarding')}))
if __name__=='__main__':main()
