"""Prepare one inert-output normal eight-call observer; no product execution."""
from pathlib import Path
import ast,difflib,hashlib,json,os
HERE=Path(__file__).resolve().parent
BASE=HERE.parent.parent/'normal-build'

def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

def jb(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()

def write(name,raw):
    with (HERE/name).open('xb') as stream:stream.write(raw)
    os.chmod(HERE/name,0o600)
    assert (HERE/name).read_bytes()==raw
    return pin(raw)

def replace(text,before,after):
    assert text.count(before)==1,(before,text.count(before))
    return text.replace(before,after,1)

def functions(text):
    return {n.name:ast.get_source_segment(text,n) for n in ast.parse(text).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}

def main():
    assert not (HERE/'attempt001').exists()
    retained=(BASE/'phase.py').read_text()
    assert pin(retained.encode())['git_blob']=='a6447ae6337a9008d770dd865c52693b4a947a02'
    relation='''        controls=json.loads(raw["source_controls"])
        traces=json.loads(raw["source_io_traces"])
        wire=json.loads(raw["portable_wire"])
        if (controls["status"]!="SOURCE_CONTROLS_AND_NORMAL_CORE_PASS" or not controls["complete_source_inverse"]
                or not controls["all_author_input_bytes_and_physical_identity_unchanged"] or controls["native_calls"]!=0
                or (controls["functions"],controls["blocks"],controls["ops"])!=(74,1310,6333)):
            raise ValueError("complete source-author controls differ")
        for field,key in (("candidate_hia","candidate_hia"),("candidate_core","candidate_author_core"),("candidate_policy","candidate_policy"),("helper","candidate_helper")):
            if controls[field]!=pin(raw[key]):raise ValueError("source-author actual bytes differ: "+field)
        if (traces["status"]!="EXACT_SOURCE_READ_COUNT_COMMIT_DATA_CONTROLS_PASS" or traces["case_count"]!=17
                or traces["native_calls"]!=0 or traces["syscalls"]!=0 or traces["native_callbacks"]!=0
                or not traces["all_successful_consumed_streams_full_bytes_equal"]
                or not traces["all_generic_file_memory_read_and_commit_traces_exact_equal"]
                or not traces["failure_codes_preserved"] or traces["failure_partial_journal_equivalence_claimed"]
                or traces["original_source"]!=pin(raw["original_policy"])
                or traces["candidate_source"]!=pin(raw["candidate_policy"])):
            raise ValueError("complete source read/count/commit data traces differ")
        if (wire["native_calls"]!=0 or not wire["selected_native_projector_not_called"]
                or not wire["old_native_projection_full_bytes_reproduced"]
                or wire["normal_reference_function"]!="hepta.hia_scalar_reference_wire.program_wire"):
            raise ValueError("portable full projection reference differs")
        if any(report["source_head"]!=config["source_head"] for report in (controls,wire)):
            raise ValueError("candidate normal source base differs")
        for variant in ("original","candidate"):
            row=wire["rows"][variant]
            if (row["canonical"]!=pin(raw[variant+"_core"]) or row["author"]!=pin(raw[variant+"_author_core"])
                    or row["projection"]!=pin(raw[variant+"_projected"])
                    or row["header_words"]!=config["projection_header_words"][variant]
                    or raw[variant+"_author_core"]!=raw[variant+"_core"]+b"\\n"):
                raise ValueError("complete portable projection or author serialization differs: "+variant)
        result["complete_source_and_portable_projection_data_relations_matched"]=True
        result["author_json_is_native_canonical_plus_one_lf"]=True
        result["source_read_trace_limitations"]={"failure_partial_journal_equivalence_claimed":False,"codec_sha_cache_qualification_claimed":False}
'''
    changes=[
        ('hepta.private-wide-chunks.normal-build-phase.v1','hepta.private-uniform-stdout.normal-build-phase.v1'),
        ('        for variant in ("original","candidate"):\n',relation+'        for variant in ("original","candidate"):\n'),
        ('!=config["projection_header_words"]:', '!=config["projection_header_words"][variant]:'),
        ('            if variant=="original" and projected!=raw["original_projected"]:\n                raise ValueError("complete original projector output differs")\n',
         '            if projected!=raw[variant+"_projected"]:\n                raise ValueError("complete normal projector output differs: "+variant)\n')]
    phase=retained
    for before,after in changes:phase=replace(phase,before,after)
    inverse=phase
    for before,after in reversed(changes):inverse=replace(inverse,after,before)
    assert inverse==retained
    oldfn,newfn=functions(retained),functions(phase)
    preserved=[k for k in oldfn if oldfn[k]==newfn[k]]
    assert preserved==['group_present','send_group','native_call','finish_call']
    finally_start='    except BaseException as exc:\n        error=exc;result["error"]=error_record(exc);result["status"]="FAIL"\n'
    assert phase[phase.index(finally_start):]==retained[retained.index(finally_start):]
    oldob=(BASE/'observe.py').read_text()
    assert pin(oldob.encode())['git_blob']=='6f14d0990c792470e136154bb2f146fc8f942eb1'
    cfg=json.loads((BASE/'INPUTS.json').read_bytes())
    newinputs={
        'candidate_hia':HERE.parent/'candidate.hepta',
        'candidate_core':HERE/'candidate.canonical.json',
        'source_controls':HERE.parent/'SOURCE_CONTROLS.json',
        'candidate_projected':HERE/'candidate.expected-projection.bin',
        'candidate_author_core':HERE.parent/'candidate.core.json',
        'original_author_core':HERE.parent.parent/'original.core.json',
        'portable_wire':HERE/'PORTABLE_WIRE_READBACK.json',
        'source_io_traces':HERE.parent/'SOURCE_IO_TRACES.json',
        'candidate_policy':HERE.parent/'candidate-policy.py.txt',
        'original_policy':HERE.parent.parent/'original-policy.py.txt',
        'candidate_helper':HERE.parent/'hia_cold_uniform_stdout_chunks.py'}
    for key,path in newinputs.items():cfg['inputs'][key]=dict(path=str(path),**pin(path.read_bytes()))
    assert len(cfg['inputs'])==25
    for key,row in cfg['inputs'].items():assert pin(Path(row['path']).read_bytes())=={k:row[k] for k in ('bytes','sha256','git_blob')},key
    wire=json.loads((HERE/'PORTABLE_WIRE_READBACK.json').read_bytes())
    cfg['projection_header_words']={v:wire['rows'][v]['header_words'] for v in ('original','candidate')}
    cfg['schema']='hepta.private-uniform-stdout.normal-build-inputs.v1'
    cfg['actual_op5_execution_qualified']=False
    cfg['source_candidate_is_isolated']=True
    cfg['sources']['phase.py']=pin(phase.encode())
    for name in ('phase_entry.py','process_owner.py','observation_io.py'):
        raw=(BASE/name).read_bytes()
        assert pin(raw)==cfg['sources'][name]
        write(name,raw)
    cfgraw=jb(cfg)
    tree=ast.parse(oldob);assignment=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='INPUT_PIN' for t in n.targets))
    oldliteral=ast.get_source_segment(oldob,assignment)
    newliteral='INPUT_PIN='+repr(pin(cfgraw))
    observer=replace(oldob,oldliteral,newliteral)
    observer=replace(observer,'hepta.private-wide-chunks.normal-build-observation.v1','hepta.private-uniform-stdout.normal-build-observation.v1')
    assert replace(replace(observer,newliteral,oldliteral),'hepta.private-uniform-stdout.normal-build-observation.v1','hepta.private-wide-chunks.normal-build-observation.v1')==oldob
    files={}
    for name,raw in [('phase.py',phase.encode()),('observe.py',observer.encode()),('INPUTS.json',cfgraw),('RETAINED_PHASE.py.txt',retained.encode()),('RETAINED_OBSERVER.py.txt',oldob.encode()),
                     ('SOURCE.diff',''.join(difflib.unified_diff(retained.splitlines(True),phase.splitlines(True),fromfile='retained-normal-phase.py',tofile='uniform-stdout-normal-phase.py')).encode()),
                     ('OBSERVER.diff',''.join(difflib.unified_diff(oldob.splitlines(True),observer.splitlines(True),fromfile='retained-normal-observer.py',tofile='uniform-stdout-normal-observer.py')).encode()),
                     ('INPUTS.diff',''.join(difflib.unified_diff((BASE/'INPUTS.json').read_text().splitlines(True),cfgraw.decode().splitlines(True),fromfile='retained-normal-INPUTS.json',tofile='uniform-stdout-normal-INPUTS.json')).encode())]:
        files[name]=write(name,raw)
    oldcfg=json.loads((BASE/'INPUTS.json').read_bytes())
    report=dict(schema='hepta.uniform-stdout-normal-build-static-review.v1',status='STATIC_PREPARATION_ONLY',native_calls=0,attempt_created=False,
        input_count=len(cfg['inputs']),input_total_bytes=sum(r['bytes'] for r in cfg['inputs'].values()),
        original_input_bindings_unchanged=[k for k in oldcfg['inputs'] if oldcfg['inputs'][k]==cfg['inputs'][k]],
        changed_candidate_inputs=[k for k in oldcfg['inputs'] if oldcfg['inputs'][k]!=cfg['inputs'][k]],
        added_data_inputs=sorted(set(cfg['inputs'])-set(oldcfg['inputs'])),
        source_head=cfg['source_head'],source_isolated_candidate=True,
        retained_phase=pin(retained.encode()),phase=pin(phase.encode()),retained_observer=pin(oldob.encode()),observer=pin(observer.encode()),
        complete_phase_inverse_exact=True,complete_observer_inverse_exact=True,full_functions_original_bytes=preserved,
        original_phase_except_finally_tail_exact=True,per_call_seconds=30,term_seconds=3,kill_seconds=3,native_calls_planned=8,
        qualification_seconds=180,cleanup_seconds=3,owner=cfg['sources']['process_owner.py'],io=cfg['sources']['observation_io.py'],entry=cfg['sources']['phase_entry.py'],
        original_core_project_flat_packet_driver_full_bytes_required=True,both_complete_projections_required=True,
        driver_outputs_must_remain_mode_0600_and_unexecuted=True,actual_op5_execution_qualified=False,performance_claimed=False,whole_cold_qualified=False,
        files=files)
    files['BINDING_REVIEW.json']=write('BINDING_REVIEW.json',jb(report))
    print(json.dumps({'status':report['status'],'input_count':report['input_count'],'input_total_bytes':report['input_total_bytes'],'files':files}))

if __name__=='__main__':main()
