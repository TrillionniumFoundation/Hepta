"""Freeze the frame-workspace successor of the ordinary eight-call compiler harness."""
from pathlib import Path
import ast,difflib,hashlib,json,os
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
RETAINED=HERE/'retained'

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def jb(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def replace(text,a,b):
    assert text.count(a)==1,(a,text.count(a))
    return text.replace(a,b,1)
def write(name,raw):
    with (HERE/name).open('xb') as stream:stream.write(raw)
    os.chmod(HERE/name,0o600)
    assert (HERE/name).read_bytes()==raw
    return pin(raw)
def functions(text):
    return {n.name:ast.get_source_segment(text,n) for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)}

RELATIONS='''        controls=json.loads(raw["source_controls"])
        model=json.loads(raw["workspace_model"])
        review=json.loads(raw["source_review"])
        wire=json.loads(raw["portable_wire"])
        if (not controls["passed"] or not controls["default_policy_full_bytes_unchanged"]
                or not controls["original_hia_full_bytes_reproduced"]
                or not controls["whole_portable_core_and_roundtrip_passed"]
                or not controls["all_explicit_source_physical_and_bytes_unchanged"]
                or controls["source_before"]!=controls["source_after"]
                or any(controls[k]!=0 for k in ("native_calls","vm_calls","external_assembler_calls"))
                or controls["forbidden_process_events"] or controls["budget_equivalence_claimed"]
                or controls["changed_core_functions"]!=["copying","frame","view"]
                or controls["unchanged_core_functions"]!=70):
            raise ValueError("complete frame source/normal Core controls differ")
        for variant in ("original","candidate"):
            metrics=controls["shapes"][variant]
            required=(73,1286,6280,7566) if variant=="original" else (73,1293,6360,7653)
            if tuple(metrics[k] for k in ("functions","blocks","ops","ops_and_terms"))!=required:
                raise ValueError("complete normal Core capacity differs: "+variant)
            for suffix,key in (("hepta","hia"),("author.core.json","author_core"),("canonical.core.json","core")):
                if controls["products"][variant+"."+suffix]!=pin(raw[variant+"_"+key]):
                    raise ValueError("normal source product bytes differ: "+variant+"."+suffix)
        for field,key in (("original_policy","original_policy"),("candidate_policy","candidate_policy"),
                          ("helper","candidate_helper"),("candidate_author","candidate_author")):
            if review[field]!=pin(raw[key]):raise ValueError("source inverse inputs differ: "+field)
        if (not review["full_policy_inverse_exact"] or not review["full_author_inverse_exact"]
                or review["default_flag"] is not False or review["original_function_count"]!=73
                or review["unchanged_full_functions"]!=70 or review["changed_functions"]!=["copying","frame","view"]):
            raise ValueError("complete source inverse review differs")
        for relative,key in (("source/original-policy.py.txt","original_policy"),
                             ("candidate/candidate-policy.py.txt","candidate_policy"),
                             ("render-source/tools/hia_cold_frame_workspace.py","candidate_helper"),
                             ("candidate/tools/generate_hia_cold_qualification_driver.py","candidate_author")):
            if controls["source_before"][relative]["pin"]!=pin(raw[key]):
                raise ValueError("actual source-author source identity differs: "+key)
        if (not model["passed"] or not model["source_bytes_unchanged"]
                or not model["full_modified_backings_and_ordered_primitive_writes_compared"]
                or not model["arbitrary_u64_wrapping_view_indices_included"]
                or not model["no_native_codegen_or_full_cold_qualification"]
                or tuple(model["totals"][k] for k in ("frame","copying","view","bounds_errors"))!=(5148,3432,624,5525)):
            raise ValueError("complete workspace source model report differs")
        for relative,key in (("source/original-policy.py.txt","original_policy"),
                             ("candidate/candidate-policy.py.txt","candidate_policy"),
                             ("candidate/tools/hia_cold_frame_workspace.py","candidate_helper"),
                             ("check_workspace_models.py","workspace_model_reader")):
            if model["source_pins"][relative]!=pin(raw[key]):
                raise ValueError("workspace source model identity differs: "+key)
        require_pin(raw["workspace_cases"],model["complete_cases_gzip"])
        case_raw=gzip.decompress(raw["workspace_cases"])
        require_pin(case_raw,model["complete_cases_expanded"])
        cases=json.loads(case_raw)
        if (len(cases)!=9204 or any(row["ordinal"]!=i or not row["complete_equal"] for i,row in enumerate(cases))
                or any(sum(row["function"]==name for row in cases)!=model["totals"][name] for name in ("frame","copying","view"))):
            raise ValueError("complete prior workspace model rows differ")
        originals=json.loads(raw["original_core"])["functions"]
        candidates=json.loads(raw["candidate_core"])["functions"]
        if (len(originals)!=73 or len(candidates)!=73
                or [a["name"] for a,b in zip(originals,candidates,strict=True) if a!=b]!=["f50","f55","f57"]):
            raise ValueError("actual whole Core function change domain differs")
        if (wire["status"]!="COMPLETE_PORTABLE_PROJECTION_DATA_PASS"
                or wire["native_calls"]!=0 or wire["vm_calls"]!=0
                or not wire["selected_native_projector_not_called"]
                or not wire["old_native_projection_full_bytes_reproduced"]
                or not wire["complete_explicit_input_bytes_and_physical_identity_unchanged"]
                or wire["source_before"]!=wire["source_after"]
                or wire["forbidden_process_events"] or wire["budget_equivalence_claimed"]
                or wire["normal_reference_function"]!="hepta.hia_scalar_reference_wire.program_wire"):
            raise ValueError("portable full projection reference differs")
        if (controls["original_source_head"]!=config["source_head"] or wire["source_head"]!=config["source_head"]
                or review["original_product_source"]!=config["source_head"]):
            raise ValueError("candidate normal source base differs")
        for variant in ("original","candidate"):
            row=wire["rows"][variant]
            if (row["canonical"]!=pin(raw[variant+"_core"]) or row["author"]!=pin(raw[variant+"_author_core"])
                    or row["projection"]!=pin(raw[variant+"_projected"])
                    or row["header_words"]!=config["projection_header_words"][variant]
                    or row["header_words_exact_decimal"]!=[str(x) for x in config["projection_header_words"][variant]]
                    or raw[variant+"_author_core"]!=raw[variant+"_core"]+b"\\n"):
                raise ValueError("complete portable projection or author serialization differs: "+variant)
        result["complete_source_and_portable_projection_data_relations_matched"]=True
        result["author_json_is_native_canonical_plus_one_lf"]=True
        result["budget_equivalence_claimed"]=False
        result["workspace_model_limitations"]={"ast_data_model_not_vm_or_native_execution":True,
            "finite_call_budget_and_vm_tick_equivalence_proven":False,
            "arbitrary_budget_failure_prefix_equivalence_claimed":False}
'''

def main():
    assert not (HERE/'attempt001').exists()
    retained=(RETAINED/'phase.py').read_text()
    oldob=(RETAINED/'observe.py').read_text()
    oldcfg=json.loads((RETAINED/'INPUTS.json').read_bytes())
    assert pin(retained.encode())['git_blob']=='c935d022bea699382fffe3afcb2ef0ebf727e434'
    assert pin(oldob.encode())['git_blob']=='3e6743bead15525f6398ceb722c9147aa9202ed3'
    first=retained.index('        controls=json.loads(raw["source_controls"])\n')
    last=retained.index('        for variant in ("original","candidate"):\n            prefix=',first)
    changes=[
        ('import hashlib,json,os,platform,signal,struct,subprocess,sys,time','import gzip,hashlib,json,os,platform,signal,struct,subprocess,sys,time'),
        ('hepta.private-uniform-stdout.normal-build-phase.v1','hepta.private-frame-workspace.normal-build-phase.v1'),
        (retained[first:last],RELATIONS)]
    phase=retained
    for a,b in changes:phase=replace(phase,a,b)
    inverse=phase
    for a,b in reversed(changes):inverse=replace(inverse,b,a)
    assert inverse==retained
    of,nf=functions(retained),functions(phase)
    preserved=[name for name in of if of[name]==nf[name]]
    assert preserved==['group_present','send_group','native_call','finish_call']
    tail='    except BaseException as exc:\n        error=exc;result["error"]=error_record(exc);result["status"]="FAIL"\n'
    assert phase[phase.index(tail):]==retained[retained.index(tail):]
    execution='        for variant in ("original","candidate"):\n            prefix='
    assert phase[phase.index(execution):]==retained[retained.index(execution):]
    cfg=json.loads(json.dumps(oldcfg))
    cfg['schema']='hepta.private-frame-workspace.normal-build-inputs.v1'
    cfg['budget_equivalence_claimed']=False
    cfg['source_candidate_is_isolated']=True
    recovered=json.loads((HERE/'RESTORED_ORIGINALS.json').read_bytes())
    paths={k:Path(v['path']) for k,v in recovered['rows'].items()}
    paths.update({
        'candidate_hia':ROOT/'render-observation-001/candidate.hepta',
        'candidate_core':ROOT/'render-observation-001/candidate.canonical.core.json',
        'candidate_author_core':ROOT/'render-observation-001/candidate.author.core.json',
        'candidate_projected':HERE/'candidate.expected-projection.bin',
        'candidate_policy':ROOT/'candidate/candidate-policy.py.txt',
        'candidate_helper':ROOT/'candidate/tools/hia_cold_frame_workspace.py',
        'candidate_author':ROOT/'candidate/tools/generate_hia_cold_qualification_driver.py',
        'source_controls':ROOT/'render-observation-001/RESULT.json',
        'source_review':ROOT/'SOURCE_REVIEW.json',
        'workspace_model':ROOT/'MODEL_READBACK.json',
        'workspace_model_reader':ROOT/'check_workspace_models.py',
        'workspace_cases':ROOT/'MODEL_CASES.json.gz',
        'portable_wire':HERE/'PORTABLE_WIRE_READBACK.json',
        'original_input_recovery':HERE/'RESTORED_ORIGINALS.json',
    })
    cfg['inputs']={k:dict(path=str(p),**pin(p.read_bytes())) for k,p in paths.items()}
    for k in recovered['rows']:
        assert {f:cfg['inputs'][k][f] for f in ('bytes','sha256','git_blob')}=={f:oldcfg['inputs'][k][f] for f in ('bytes','sha256','git_blob')}
    wire=json.loads((HERE/'PORTABLE_WIRE_READBACK.json').read_bytes())
    cfg['projection_header_words']={v:wire['rows'][v]['header_words'] for v in ('original','candidate')}
    cfg['projection_header_words_exact_decimal']={v:wire['rows'][v]['header_words_exact_decimal'] for v in ('original','candidate')}
    cfg['sources']['phase.py']=pin(phase.encode())
    for name in ('phase_entry.py','process_owner.py','observation_io.py'):
        raw=(RETAINED/name).read_bytes()
        assert pin(raw)==cfg['sources'][name]
        write(name,raw)
    cfgraw=jb(cfg)
    node=next(n for n in ast.parse(oldob).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='INPUT_PIN' for t in n.targets))
    oldliteral=ast.get_source_segment(oldob,node)
    newliteral='INPUT_PIN='+repr(pin(cfgraw))
    observer=replace(oldob,oldliteral,newliteral)
    observer=replace(observer,'hepta.private-uniform-stdout.normal-build-observation.v1','hepta.private-frame-workspace.normal-build-observation.v1')
    assert replace(replace(observer,newliteral,oldliteral),'hepta.private-frame-workspace.normal-build-observation.v1','hepta.private-uniform-stdout.normal-build-observation.v1')==oldob
    files={}
    for name,data in [
        ('phase.py',phase.encode()),('observe.py',observer.encode()),('INPUTS.json',cfgraw),
        ('SOURCE.diff',''.join(difflib.unified_diff(retained.splitlines(True),phase.splitlines(True),fromfile='retained-normal8-phase.py',tofile='frame-workspace-normal8-phase.py')).encode()),
        ('OBSERVER.diff',''.join(difflib.unified_diff(oldob.splitlines(True),observer.splitlines(True),fromfile='retained-normal8-observer.py',tofile='frame-workspace-normal8-observer.py')).encode()),
        ('INPUTS.diff',''.join(difflib.unified_diff((RETAINED/'INPUTS.json').read_text().splitlines(True),cfgraw.decode().splitlines(True),fromfile='retained-normal8-INPUTS.json',tofile='frame-workspace-normal8-INPUTS.json')).encode()),
        ('TRANSFORMATIONS.json',jb([{'before':a,'after':b} for a,b in changes])),
    ]:files[name]=write(name,data)
    review={
      'schema':'hepta.frame-workspace-normal8-static.v1','status':'STATIC_PREPARATION_ONLY','native_calls':0,
      'source_head':cfg['source_head'],'attempt_created':False,'input_count':len(paths),
      'input_total_bytes':sum(x['bytes'] for x in cfg['inputs'].values()),
      'retained_phase':pin(retained.encode()),'phase':pin(phase.encode()),
      'retained_observer':pin(oldob.encode()),'observer':pin(observer.encode()),
      'complete_phase_inverse_exact':True,'complete_observer_inverse_exact':True,
      'full_functions_original_bytes':preserved,'original_execution_and_exception_finally_tail_exact':True,
      'original_product_input_bytes_retained':list(recovered['rows']),
      'original_physical_continuity_claimed':False,
      'per_call_seconds':30,'term_seconds':3,'kill_seconds':3,'native_calls_planned':8,
      'qualification_seconds':180,'cleanup_seconds':3,
      'owner':cfg['sources']['process_owner.py'],'io':cfg['sources']['observation_io.py'],'entry':cfg['sources']['phase_entry.py'],
      'both_complete_core_and_projections_required':True,'old_flat_packet_driver_full_bytes_required':True,
      'driver_outputs_mode_0600_and_unexecuted':True,'budget_equivalence_claimed':False,
      'model_scope':'AST sparse backing/ordered primitive writes, not call-budget/VM/native execution',
      'performance_claimed':False,'whole_cold_qualified':False,'default_flag':False,
      'projection_header_words_exact_decimal':cfg['projection_header_words_exact_decimal'],'files':files
    }
    files['BINDING_REVIEW.json']=write('BINDING_REVIEW.json',jb(review))
    print(json.dumps({'status':review['status'],'input_count':review['input_count'],
                     'input_total_bytes':review['input_total_bytes'],'files':files}))
if __name__=='__main__':main()
