"""Read frozen semantic sources and data. No project import or native call."""
from pathlib import Path
import ast, hashlib, json, os, stat, struct, time, traceback
ROOT=Path('/tmp/hia-generic-budgeted-core-001/ordinary-semantic-v1')
OBS=ROOT/'observation'
OLD=Path('/tmp/hia-private-header-core128-001/ordinary-experiment-v2/original')
OUT=Path('/tmp/hia-platform-generic-semantic-peer-001')
SEEN={}
RAW={}

def pin(b):
    return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())

def stamp(s):
    return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]

def parents(p):
    rows=[]
    for q in p.parents:
        s=q.lstat(); assert stat.S_ISDIR(s.st_mode)
        rows.append([str(q),s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid])
    return rows

def read(p,expect=None):
    p=Path(p); par=parents(p); s=p.lstat(); assert stat.S_ISREG(s.st_mode),str(p)
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        assert stamp(os.fstat(fd))==stamp(s)
        with os.fdopen(fd,'rb',closefd=False) as f: b=f.read()
        assert stamp(os.fstat(fd))==stamp(s)
    finally: os.close(fd)
    assert stamp(p.lstat())==stamp(s) and parents(p)==par
    v=pin(b)
    if expect:
        for k in ('bytes','sha256','git_blob'):
            if k in expect: assert v[k]==expect[k],(str(p),k)
        if 'mode' in expect: assert stat.S_IMODE(s.st_mode)==expect['mode'],str(p)
    rec=dict(v,physical=stamp(s),parents=par); key=str(p)
    if key in SEEN: assert SEEN[key]==rec,('changed',key)
    SEEN[key]=rec; RAW[key]=b
    return b

def data(p,expect=None): return json.loads(read(p,expect))

def segments(b):
    lines=b.splitlines(keepends=True); out={}
    for n in ast.parse(b).body:
        if isinstance(n,(ast.FunctionDef,ast.ClassDef)):
            start=min([n.lineno]+[d.lineno for d in n.decorator_list])
            out[n.name]=b''.join(lines[start-1:n.end_lineno])
    return out

def literal(b,name):
    for n in ast.parse(b).body:
        if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id==name for x in n.targets):
            return ast.literal_eval(n.value)
    raise AssertionError(name)

def inverse(kind,old,new,helpers,tail_bytes,tail_git):
    rows=data(OBS/(kind+'_REPLACEMENTS.json')); f=old.decode(); r=new.decode()
    for row in rows:
        assert f.count(row['before'])==row['count']; f=f.replace(row['before'],row['after'])
    for row in reversed(rows):
        assert r.count(row['after'])==row['count']; r=r.replace(row['after'],row['before'])
    assert f.encode()==new and r.encode()==old
    a,b=segments(old),segments(new)
    for name in helpers: assert a[name]==b[name],name
    assert old[-tail_bytes:]==new[-tail_bytes:] and pin(new[-tail_bytes:])['git_blob']==tail_git
    return dict(before=pin(old),after=pin(new),forward_inverse=True,
                helpers={n:pin(b[n]) for n in helpers},complete_failure_finally_tail=pin(new[-tail_bytes:]))

def op(kind,args,attrs,out): return dict(op=kind,args=args,attrs=attrs,out=out)
def nv(name,typ): return dict(name=name,type=typ)

def numeric(core,seed,expected,workspace):
    fs=core['functions']; assert len(fs)==65 and [f['name'] for f in fs]==['f'+str(i) for i in range(65)]
    value=int.from_bytes(seed,'little'); original=value; count=0
    for i,f in enumerate(fs[1:],1):
        ps=[nv('v0','u64')]; ops=[op('const',[],{'value':i},[nv('v1','u64')])]
        for j in range(2,129):
            arg='v0' if j==2 else 'v'+str(j-1)
            ops.append(op('int.add.wrap',[arg,'v1'],{},[nv('v'+str(j),'u64')]))
            value=(value+i)%2**64
        exact=dict(name='f'+str(i),params=ps,returns=['u64'],effects=['read','write','trap'],entry='b0',
                   blocks=[dict(id='b0',params=ps,ops=ops,term={'op':'ret','values':['v128']})])
        assert f==exact,('helper',i); count+=len(ops)
    ps=[nv('v0','readbuf'),nv('v1','mutbuf'),nv('v2','mutbuf')]
    ops=[op('const',[],{'value':0},[nv('v3','u64')]),op('int.cast',['v3'],{'mode':'wrap'},[nv('v4','usize')]),
         op('buffer.load.u64.le',['v0','v4'],{},[nv('v5','u64')])]
    for i in range(1,65): ops.append(op('call',['v'+str(i+4)],{'function':'f'+str(i)},[nv('v'+str(i+5),'u64')]))
    ops.extend([op('buffer.store.u64.le',['v1','v4','v69'],{},[]),op('const',[],{'value':8},[nv('v70','u64')]),
                op('int.cast',['v70'],{'mode':'wrap'},[nv('v71','u32')])])
    exact=dict(name='f0',params=ps,returns=['u32'],effects=['read','write','trap'],entry='b0',
               blocks=[dict(id='b0',params=ps,ops=ops,term={'op':'ret','values':['v71']})])
    assert fs[0]==exact and count+len(ops)==8262
    formula=(original+127*(64*65//2))%2**64
    assert len(seed)==8 and original==2**64-101 and value==formula==264059
    assert expected==value.to_bytes(8,'little') and workspace==bytes(1<<20)
    return dict(full_65_function_AST_pattern_checked=True,operations=8262,calls=64,
                seed_u64_decimal=str(original),result_u64_decimal=str(value),independent_closed_form_equal=True,
                output=pin(expected),full_output=pin(expected+bytes([165])*((1<<20)-8)),workspace=pin(workspace),
                result_slot=pin((8).to_bytes(8,'little')+bytes([165])*8),logical_u32_return=8,
                machine_refinement_or_budget_equivalence_proved=False)

def check_observer(cfg):
    outer=read(OBS/'observe_compiler.py',dict(bytes=33805,git_blob='08a55e6bcd78db6b0759e835702fca0c29512d1a'))
    phase=read(OBS/'component_phase.py',dict(bytes=13545,git_blob='49ff982d5145cb33c1ae69005e264bbe8cf7c17c'))
    oldouter=read(OLD/'observe_compiler.py',dict(bytes=33901,git_blob='8549586256f9e26650e8eb038ee06c34c2b1db88'))
    oldphase=read(OLD/'component_phase.py',dict(bytes=13523,git_blob='5e60ab26a07230e7381388f15de044b34ee0c322'))
    out=inverse('OBSERVER',oldouter,outer,
        ['bound','capture_host_interpreter','group_exists','run_stage','snapshot_frozen','wait_group'],
        2396,'51844719d96a40751ce6a3983f9c39470e05f7c9')
    ph=inverse('PHASE',oldphase,phase,['no_ambient_selection','save_observation'],
        2901,'17766dcb81c58c9fdd5100607aa54f7ed4123cd0')
    ip=pin(RAW[str(OBS/'INPUTS.json')])
    assert literal(outer,'INPUTS_PIN')==literal(phase,'INPUTS_PIN')==ip
    assert literal(outer,'PHASES')==literal(phase,'PHASES')==('prepare','compile','inspect')
    of=literal(outer,'OBSERVER_FILES'); assert len(of)==7
    for name in sorted(of): read(OBS/name)
    host=data(OBS/'HOST_INTERPRETER.json',cfg['host_declaration_pin'])
    assert literal(outer,'HOST_INTERPRETER_PIN')==pin(RAW[str(OBS/'HOST_INTERPRETER.json')])
    assert host['path']==cfg['host_interpreter_path']; read(host['path'],host['pin'])
    h=SEEN[host['path']]['physical']; assert h==host['physical']
    assert h[3:6]==[host['expected_nlink'],host['expected_uid'],host['expected_gid']]
    assert stat.S_IMODE(h[2])==host['expected_mode'] and host['executed_python_code_attested'] is False
    return dict(observer=out,phase=ph,host_pin=host['pin'],inputs_pin=ip)

def check_sources(cfg):
    m=data(OUT/'SOURCE_METADATA.json'); declared=data(OBS/'DECLARED_INPUTS.json')
    assert declared['inputs']==pin(RAW[str(OBS/'INPUTS.json')])
    assert declared['source_files']==167 and declared['new_product_calls_by_preparation']==0
    assert declared['source_commit']==dict(commit=m['source'],tree=m['tree'],parent=m['parent'])
    assert cfg['source_commit']==m['source'] and cfg['source_tree']==m['tree']
    assert m['complete_public_metadata_merkle_verified'] is True
    public={r['path']:r for r in m['source_subset']}; src=Path(cfg['source_root'])
    assert len(cfg['source_files'])==len(public)==167
    for name,expected in cfg['source_files'].items():
        raw=read(src/name,expected); p=public[name]
        assert p['bytes']==len(raw) and p['git_blob']==pin(raw)['git_blob']
        assert p['git_mode']==('100755' if expected['mode']&0o111 else '100644')
    oldcfg=data('/tmp/hia-generic-budgeted-core-001/native-witness-v2/INPUTS.json')
    assert len(oldcfg['source_files'])==165
    assert all(cfg['source_files'][n]==p for n,p in oldcfg['source_files'].items())
    assert sorted(set(cfg['source_files'])-set(oldcfg['source_files']))==[
        'hepta/hia_generic_budgeted_capacity_experiment.py','tools/prepare_hia_generic_budgeted_capacity_experiment.py']
    cons=read(src/'hepta/hia_generic_budgeted_capacity_experiment.py')
    oldcons=read('/tmp/hia-private-header-core128-001/ordinary-experiment-v1/source/hepta/hia_private_header_core_experiment.py',
                 dict(bytes=21788,git_blob='4db31cf05555fe63837cb358a06d14ddbcd07809'))
    cls={}
    for name in ('CurrentCoreCompilation','NativeCurrentCoreCompiler'):
        a,b=segments(oldcons)[name],segments(cons)[name]; assert a==b,name; cls[name]=pin(b)
    return dict(source_commit=m['source'],source_tree=m['tree'],repository_metadata_files=m['files'],
                repository_metadata_bytes=m['bytes'],actual_source_files=167,retained_sources_unchanged=165,
                public_merkle_verified=True,full_repository_physical_attestation=False,
                unchanged_native_classes=cls,new_source_files=m['changes'])

def check_build(cfg):
    build=Path(cfg['build_root']); selected=cfg['build']['selected_files']; assert len(selected)==15
    for name,p in selected.items(): read(build/name,p)
    br=data(build/'RESULT.json'); rb=data(cfg['build_readback_path'],cfg['build']['independent_readback']['pin'])
    assert br['success'] is True and br['completed_native_component_calls']==5 and len(br['phases'])==7
    assert br['target_executed'] is False and rb['component_result']==pin(RAW[str(build/'RESULT.json')])
    assert rb['original_phases']==7 and rb['original_component_calls']==5
    assert rb['native_calls_run']==0 and rb['target_executed'] is False
    assert rb['complete_object_text_with_only_real_relocations_matches_final_image'] is True
    payload=RAW[str(build/'05-link/output.bin')]; image,desc=payload[:-256],payload[-256:]
    assert pin(image)==cfg['expected_build_image']==rb['image'] and pin(desc)==rb['descriptor']
    w=rb['wrapper_offset']; budget=(6*1024*1024<<9)|256
    assert rb['root_initial_budget']==budget
    assert image[w:w+5]==bytes.fromhex('554889e5ba')
    assert struct.unpack_from('<I',image,w+5)[0]==budget and image[w+9]==0xe8
    assert image[w+14:w+18]==bytes.fromhex('31c0c9c3')
    target=w+14+struct.unpack_from('<i',image,w+10)[0]; assert target==rb['wrapper_target']
    core=read(Path(cfg['source_root'])/cfg['witness_core']['path'],cfg['witness_core'])
    assert core==RAW[str(build/'00-prepare/projection/complete.core.json')]
    seed=read(cfg['actual_input']['path'],cfg['actual_input'])
    expected=read(cfg['reference_path'],cfg['reference']['expected'])
    workspace=read(cfg['reference_workspace_path'],cfg['reference']['expected_workspace'])
    num=numeric(json.loads(core),seed,expected,workspace)
    assert cfg['limits']['phase_seconds']==dict(prepare=60,compile=30,inspect=60)
    assert cfg['limits']['term_seconds']==cfg['limits']['kill_seconds']==3
    assert cfg['limits']['compiled_output_executions']==0 and cfg['new_native_component_calls']==1
    assert cfg['installed_entry_requested'] is False and cfg['normal_compiler_selection_consumed'] is False
    assert cfg['normal_component_production_created'] is False
    return dict(actual_build_files=15,actual_image=pin(image),wrapper_offset=w,wrapper_target=target,
                root_budget=budget,finite_numeric_reference=num,limits=cfg['limits'])

def main():
    result=dict(schema='hepta.audit.platform-generic-semantic-source-peer.v1',status='FAIL',
                project_imports=0,native_calls=0,normal_cold_installed_qualification=False)
    start=time.monotonic_ns()
    try:
        cfg=data(OBS/'INPUTS.json',dict(bytes=48502,git_blob='b3c5bbbe49f9701d4ce8d44c0fa771879a7df837'))
        result.update(check_observer(cfg)); result.update(check_sources(cfg)); result.update(check_build(cfg))
        assert not (ROOT/'attempt001').exists() and not (OBS/'attempt001').exists()
        result.update(status='SOURCE_REVIEW_GO',fresh_complete_read=True,historical_physical_stamps_inherited=False,
                      requested_new_ordinary_component_calls=1,requested_emitted_output_executions=0)
    except BaseException as exc:
        result['error']=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
    finally:
        for path,before in list(SEEN.items()):
            try: read(path); assert SEEN[path]==before
            except BaseException as exc: result.setdefault('final_read_errors',{})[path]=str(exc)
        if result.get('final_read_errors'): result['status']='FAIL'
        result['all_files']=SEEN; result['read_file_count']=len(SEEN)
        result['read_bytes']=sum(v['bytes'] for v in SEEN.values())
        result['full_before_after_equal']=not result.get('final_read_errors')
        result['wall_ns']=time.monotonic_ns()-start
        (OUT/'READBACK.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps({k:result[k] for k in ('status','read_file_count','read_bytes','wall_ns')}))
        if 'error' in result: print(json.dumps(result['error']))
    return 0 if result['status']=='SOURCE_REVIEW_GO' else 1

if __name__=='__main__': raise SystemExit(main())
