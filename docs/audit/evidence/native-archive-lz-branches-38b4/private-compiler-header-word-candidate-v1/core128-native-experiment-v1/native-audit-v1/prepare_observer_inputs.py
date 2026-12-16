"""Recover exact retained inputs and bind one isolated128 seven-phase/five-call experiment."""
from pathlib import Path
import ast,copy,difflib,hashlib,json,os,stat,sys
P=Path(__file__).resolve().parents[1];H=Path(__file__).resolve().parent;S=H/'source';R=H/'recovered-producers'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def wire(x):return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
def write(path,raw,mode=0o644):
 path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('xb') as f:f.write(raw)
 path.chmod(mode);assert path.read_bytes()==raw and stat.S_IMODE(path.stat().st_mode)==mode
def check(raw,row):assert pin(raw)=={k:row[k] for k in ('bytes','sha256','git_blob')}
old=json.loads((P/'audit-original/module-build/INPUTS.json').read_bytes())
capsule=json.loads((P/'audit-original/CAPSULE_MEMBERS.json').read_bytes());cas={}
for row in capsule['members']:
 path=P/'audit-original/capsule'/row['path'];raw=path.read_bytes();check(raw,row);cas[row['git_blob']]=path
for path in sorted((P/'recovery-cas/blobs').iterdir()):
 assert pin(path.read_bytes())['git_blob']==path.name;cas[path.name]=path
recovery=json.loads((P/'SOURCE_RECOVERY_PLAN.json').read_bytes())
S.mkdir(mode=0o700);R.mkdir(mode=0o700)
for path,row in old['source_files'].items():
 origin=Path(recovery['found'][path]) if path in recovery['found'] else cas[row['git_blob']]
 raw=origin.read_bytes();check(raw,row);write(S/path,raw,row['mode'])
new_files=json.loads((P/'normal-integration-v2/STATIC_REVIEW.json').read_bytes())['all_files']
assert len(new_files)==8
author_result=json.loads((P/'normal-author-attempt001/RESULT.json').read_bytes())
assert author_result['passed'] is True and author_result['before']==author_result['after']
for path,row in new_files.items():
 raw=(P/'normal-integration-v2'/path).read_bytes();check(raw,row)
 if path=='examples/hia_bootstrap/selfhost_private_header_word.hepta':
  actual=(P/'normal-author-attempt001/generated.hepta').read_bytes();assert actual==raw and pin(actual)==author_result['output']['pin']
 write(S/path,raw)
old_prefix='/workspace/scratch/38b49c2e4241/platform-38b4/'
new_prefix=str(R)+'/'
def remap(obj):
 if isinstance(obj,str) and obj.startswith(old_prefix):return new_prefix+obj[len(old_prefix):]
 if isinstance(obj,list):return [remap(x) for x in obj]
 if isinstance(obj,dict):return {k:remap(v) for k,v in obj.items()}
 return obj
config=remap(copy.deepcopy(old))
for oldrow,row in zip(old['producer_files'],config['producer_files']):
 raw=cas[oldrow['git_blob']].read_bytes();check(raw,oldrow);write(Path(row['path']),raw,row['mode'])
config['component_producer_source_candidate']=config.pop('source_candidate')
config['component_producer_source_tree']=config.pop('source_tree')
config['source_root']=str(S)
config['source_files']={p.relative_to(S).as_posix():{**pin(p.read_bytes()),'mode':stat.S_IMODE(p.stat().st_mode)} for p in sorted(S.rglob('*')) if p.is_file()}
assert len(config['source_files'])==155
for name,row in old['source_files'].items():assert config['source_files'][name]==row
config['predecessor_compiler_source']=old['actual_compiler_source']
config['predecessor_compiler_source_pin']=old['actual_compiler_source_pin']
config['actual_compiler_source']='examples/hia_bootstrap/selfhost_private_header_word.hepta'
config['actual_compiler_source_pin']=pin((S/config['actual_compiler_source']).read_bytes())
config['source_profile']='hepta.hia.private-header-compiler-complete-modules.v1'
config['schema']='hepta.audit.private-header-core128-module-inputs.v1'
config['scope']='isolated128 module/ABI/link experiment; retains real prior components and all original producer streams; not normal COMPONENT_PRODUCTION or complete cold'
config['recovery']={'kind':'exact-byte recovery from fixed public originals plus separately authored private-header source',
 'old_physical_stamps_inherited':False,'previous_module_calls_inherited':0,'original_source_files':147,
 'added_source_files':8,'source_files':155,'retained_component_calls_repeated':False,
 'component_source_commit':old['source_candidate'],'component_source_tree':old['source_tree'],
 'candidate_source_is_complete_repository':False}
author={}
for name,rel in [('result','normal-author-attempt001/RESULT.json'),('readback','NORMAL_AUTHOR_READBACK.json'),
 ('hia','normal-author-attempt001/generated.hepta'),('core','normal-author-attempt001/generated.canonical.core.json'),
 ('capsule','normal-custody/NORMAL_AUTHOR_ORIGINALS.zip'),('capsule_manifest','normal-custody/MANIFEST.json'),
 ('capsule_readback','normal-custody/READBACK.json')]:
 raw=(P/rel).read_bytes();target=R/'private-header-author'/Path(rel).name
 if target.exists():target=R/'private-header-author'/(name+'-'+Path(rel).name)
 write(target,raw,0o600);row={'path':str(target),**pin(raw),'mode':0o600,'group':'private_header_author'}
 config['producer_files'].append(row);author[name]=row
config['private_header_author']=author
assert len(config['producer_files'])==106
write(H/'INPUTS.json',wire(config));inputs_pin=pin((H/'INPUTS.json').read_bytes())
original_outer=(P/'audit-original/module-build/observe_module_build.py').read_text()
original_phase=(P/'audit-original/module-build/component_phase.py').read_text()
original_io=(P/'audit-original/module-build/observation_io.py').read_bytes()
host_old=json.loads((P/'audit-original/capsule/current-budgeted-core-build-001/HOST_INTERPRETER.json').read_bytes())
host_path=Path(sys.executable).resolve(strict=True);v=host_path.lstat();host_raw=host_path.read_bytes()
host={**host_old,'path':str(host_path),'expected_uid':v.st_uid,'expected_gid':v.st_gid,'expected_nlink':v.st_nlink,
 'expected_mode':stat.S_IMODE(v.st_mode),'physical':[v.st_dev,v.st_ino,v.st_mode,v.st_nlink,v.st_uid,v.st_gid,v.st_size,v.st_mtime_ns,v.st_ctime_ns],
 'pin':pin(host_raw),'prior_attempt':'original retained127 observation','prior_attempt_status':'not inherited; new declaration of the same configured interpreter'}
assert host_path==Path('/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python3.12')
assert pin(host_path.read_bytes())==host['pin']
write(H/'HOST_INTERPRETER.json',wire(host));host_pin=pin((H/'HOST_INTERPRETER.json').read_bytes())
replacements=json.loads((P/'normal-integration-v1/review/REPLACEMENTS.json').read_bytes())['phase']
phase=original_phase;phase_changes=[]
for row in replacements:
 assert phase.count(row['old'])==row['occurrences'];phase=phase.replace(row['old'],row['new']);phase_changes.append(row)
guard=('            projection = project_private_header_compiler_core(source_raw, predecessor_raw)\n',
       '            if config["source_profile"] != CURRENT_PROFILE:\n                raise ValueError("explicit source profile differs from the parent configuration")\n            projection = project_private_header_compiler_core(source_raw, predecessor_raw)\n')
assert phase.count(guard[0])==1;phase=phase.replace(*guard);phase_changes.append({'old':guard[0],'new':guard[1],'occurrences':1})
old_inputs=next(line for line in original_phase.splitlines() if line.startswith('INPUTS_PIN = '))
phase=phase.replace(old_inputs,'INPUTS_PIN = '+repr(inputs_pin),1);phase_changes.append({'old':old_inputs,'new':'INPUTS_PIN = '+repr(inputs_pin),'occurrences':1})
outer=original_outer;outer_changes=[]
def change(oldtext,newtext,count=1):
 global outer
 assert outer.count(oldtext)==count;outer=outer.replace(oldtext,newtext);outer_changes.append({'old':oldtext,'new':newtext,'occurrences':count})
change(next(line for line in original_outer.splitlines() if line.startswith('INPUTS_PIN = ')),'INPUTS_PIN = '+repr(inputs_pin))
change(next(line for line in original_outer.splitlines() if line.startswith('HOST_INTERPRETER_PIN = ')),'HOST_INTERPRETER_PIN = '+repr(host_pin))
change('"""Observe one fixed normal two-module complete Core build; never call the produced entry."""',
 '"""Observe one isolated128 module experiment using retained actual components; never call the produced entry."""')
change('report["source_candidate"] != config["source_candidate"]','report["source_candidate"] != config["component_producer_source_candidate"]')
change('report["source_tree"] != config["source_tree"]','report["source_tree"] != config["component_producer_source_tree"]')
change('"schema": "hepta.current-budgeted-module-build-observation.v1"','"schema": "hepta.audit.private-header-module-build-observation.v1"')
change('              "physical_source_is_complete_repository": False}',
 '              "physical_source_is_complete_repository": False,\n              "observation_domain": "isolated-private-header-128-module-experiment",\n              "normal_component_production_created": False,\n              "normal_128_compiler_publication_created": False}')
newfn='''def verify_private_header_author(config):
    """Bind actual ordinary source-author outputs, without importing or executing the author."""
    if config["schema"] != "hepta.audit.private-header-core128-module-inputs.v1":
        raise ValueError("explicit isolated experiment configuration differs")
    if config["source_profile"] != "hepta.hia.private-header-compiler-complete-modules.v1":
        raise ValueError("explicit128 source profile differs")
    files = {}
    for name, row in config["private_header_author"].items():
        raw, observed = capture(Path(row["path"]))
        require_pin(raw, row)
        if observed["mode"] != row["mode"]:
            raise ValueError("retained source-author mode differs")
        files[name] = raw
    report, readback = parse_json(files["result"]), parse_json(files["readback"])
    if (report["passed"] is not True or report["before"] != report["after"]
            or len(report["before"]) != 88 or report["forbidden_events"]
            or report["unexpected_project_files"]
            or report["native_product_calls"] != 0 or report["vm_calls"] != 0
            or report["external_assembler_calls"] != 0
            or readback["status"] != "NORMAL_AUTHOR_FULL_READBACK_PASS"
            or readback["result"] != pin(files["result"])
            or [row["name"] for row in report["calls"]] != ["generate", "check"]
            or any(row["returncode"] != 0 for row in report["calls"])):
        raise ValueError("actual normal source-author receipts differ")
    source, _ = capture(Path(config["source_root"]) / config["actual_compiler_source"])
    predecessor, _ = capture(Path(config["source_root"]) / config["predecessor_compiler_source"])
    require_pin(source, config["actual_compiler_source_pin"])
    require_pin(predecessor, config["predecessor_compiler_source_pin"])
    if (source != files["hia"] or pin(source) != report["output"]["pin"]
            or pin(source) != report["products"]["generated.hepta"]
            or pin(files["core"]) != report["products"]["generated.canonical.core.json"]):
        raise ValueError("actual generated HIA or canonical Core differs")
    custody = parse_json(files["capsule_readback"])
    if (custody["status"] != "COMPLETE_NORMAL_AUTHOR_CAPSULE_READBACK_PASS"
            or custody["zip"] != pin(files["capsule"])
            or custody["manifest"] != pin(files["capsule_manifest"])):
        raise ValueError("complete retained author custody differs")
    return {"actual_author_result": pin(files["result"]), "author_readback": pin(files["readback"]),
            "source": pin(source), "predecessor_source": pin(predecessor),
            "source_profile": config["source_profile"], "new_author_calls": 0,
            "normal_component_production_claimed": False}


'''
change('def main():\n',newfn+'def main():\n')
change('        producer_verification = verify_current_producers(config)\n',
 '        author_verification = verify_private_header_author(config)\n        save_json(out / "PRIVATE_HEADER_AUTHOR.json", author_verification)\n        producer_verification = verify_current_producers(config)\n')
for new,old,rows in ((phase,original_phase,phase_changes),(outer,original_outer,outer_changes)):
 inverse=new
 for row in reversed(rows):
  assert inverse.count(row['new'])==row['occurrences'];inverse=inverse.replace(row['new'],row['old'])
 assert inverse==old
 ast.parse(new)
write(H/'component_phase.py',phase.encode());write(H/'observe_module_build.py',outer.encode());write(H/'observation_io.py',original_io)
files=('INPUTS.json','prepare_observer_inputs.py','observation_io.py','component_phase.py','observe_module_build.py','HOST_INTERPRETER.json')
manifest={'schema':'hepta.current-budgeted-observer-files.v1','files':{n:pin((H/n).read_bytes()) for n in files}}
write(H/'OBSERVER_FILES.json',wire(manifest))
def fn(s,name):
 n=next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name==name);return ''.join(s.splitlines(True)[n.lineno-1:n.end_lineno])
for name in ('bound','capture_host_interpreter','snapshot_frozen','group_exists','wait_group','run_stage','verify_producers'):
 assert fn(original_outer,name)==fn(outer,name)
tail=original_outer[original_outer.rindex('    except BaseException as error:\n        result["first_exception"]'):]
assert outer.endswith(tail)
phase_tail=original_phase[original_phase.index('    except BaseException as error:\n        record["first_exception"]'):]
assert phase.endswith(phase_tail)
review={'schema':'hepta.audit.private-header128-module-static.v1','status':'STATIC_FULL_INVERSE_PASS',
 'original_outer':pin(original_outer.encode()),'observer':pin(outer.encode()),'original_phase':pin(original_phase.encode()),'phase':pin(phase.encode()),
 'io_exact':pin(original_io),'inputs':inputs_pin,'host_interpreter_declaration':host_pin,
 'source_file_count':155,'retained_source_files_exact':147,'added_source_files':8,'producer_files':106,'original_producer_files_exact':99,
 'original_owned_runner_exact':pin(fn(original_outer,'run_stage').encode()),'outer_exception_finally_exact':pin(tail.encode()),'phase_exception_finally_exact':pin(phase_tail.encode()),
 'seven_phases_five_calls':True,'limits':config['limits'],'old_calls_repeated':False,
 'no_attempt_created':not (H/'attempt001').exists(),'normal128_publication_schema_intentionally_not_accepted':True,
 'source_profile':config['source_profile'],'actual_compiler_source':config['actual_compiler_source_pin'],'predecessor_source':config['predecessor_compiler_source_pin'],
 'normal_v2_consumer_receipt_relationship_added':True,'native_calls':0,'target_executed':False}
write(H/'STATIC_REVIEW.json',wire(review))
write(H/'REPLACEMENTS.json',wire({'outer':outer_changes,'phase':phase_changes}))
for name,a,b in [('OBSERVER',original_outer,outer),('PHASE',original_phase,phase)]:
 write(H/(name+'.diff'),''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='retained/'+name,tofile='explicit128/'+name)).encode())
print(json.dumps(review,sort_keys=True))
