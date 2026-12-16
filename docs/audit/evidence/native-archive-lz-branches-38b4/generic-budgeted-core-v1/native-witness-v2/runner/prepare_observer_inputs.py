"""Bind one explicit whole-program capacity observation to retained real components."""
from pathlib import Path
import ast,copy,difflib,hashlib,json,os,stat,sys
P=Path(__file__).resolve().parent;H=P/'native-witness-v2';S=P/'source'
OLD=Path('/tmp/hia-private-header-core128-001/native-audit-v1')
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def wire(x):return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
def check(raw,row):assert pin(raw)=={k:row[k] for k in ('bytes','sha256','git_blob')}
def write(path,raw,mode=0o644):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(raw)
    path.chmod(mode);assert path.read_bytes()==raw

H.mkdir(mode=0o700)
old=json.loads((OLD/'INPUTS.json').read_bytes());config=copy.deepcopy(old)
config['producer_files']=[r for r in config['producer_files'] if r['group']!='private_header_author']
assert len(config['producer_files'])==99
for row in config['producer_files']:
    actual=Path(row['path']);check(actual.read_bytes(),row)
    assert stat.S_IMODE(actual.lstat().st_mode)==row['mode']
for key in ['private_header_author','predecessor_compiler_source','predecessor_compiler_source_pin','actual_compiler_source','actual_compiler_source_pin']:
    config.pop(key)
config['source_root']=str(S)
config['source_files']={p.relative_to(S).as_posix():{**pin(p.read_bytes()),'mode':stat.S_IMODE(p.stat().st_mode)} for p in sorted(S.rglob('*')) if p.is_file()}
assert len(config['source_files'])==165
for name,row in old['source_files'].items():assert config['source_files'][name]==row
config.update({'schema':'hepta.audit.generic-budgeted-capacity-inputs.v1',
    'source_profile':'hepta.hia.generic-budgeted-complete-modules.v1','input_kind':'hia-source','public_entry':'f0',
    'actual_program_source':'examples/hia_capacity/generic_budgeted_8262.hepta',
    'actual_partition':'examples/hia_capacity/generic_budgeted_8262.partition.json',
    'source_candidate':'d451e62cab847b6ef90e19644303652c935d8148',
    'source_tree':'346b1d315effc98aac83d5afd0de8a851f049c61',
    'scope':'explicit whole-program capacity witness; real retained frontend/object/linker; no normal production or cold qualification'})
config['actual_program_source_pin']=pin((S/config['actual_program_source']).read_bytes())
config['actual_partition_pin']=pin((S/config['actual_partition']).read_bytes())
config['recovery']={'kind':'new capture of unchanged retained producer originals and explicit generic whole-program source',
    'old_physical_stamps_inherited':False,'previous_module_calls_inherited':0,
    'original_source_files':157,'added_source_files':8,'source_files':165,
    'retained_component_calls_repeated':False,'component_source_commit':config['component_producer_source_candidate'],
    'component_source_tree':config['component_producer_source_tree'],'candidate_source_is_complete_repository':False}
config['expected_capacity']={'functions':65,'ordinary_operations':8262,'module_operations':[4166,4096],
    'module_definitions':[33,32],'module_imports':[32,0],'module_function_records':[65,32],
    'complete_calls':64,'cross_module_calls':32,'output_bytes':8,'increment_modulo_u64':264160}
source_data={}
for label,relative in [('result','source-data-attempt001/RESULT.json'),('readback','source-data-readback-v1/READBACK.json'),
    ('hia','source-data-attempt001/generated/generic_budgeted_8262.hepta'),
    ('core','source-data-attempt001/generated/generic_budgeted_8262.core.json'),
    ('partition','source-data-attempt001/generated/generic_budgeted_8262.partition.json'),
    ('projection','source-data-attempt001/hia-requests/projection.json'),
    ('requests','source-data-attempt001/hia-requests/requests.json'),
    ('capsule','source-data-readback-v1/ORIGINALS.zip'),('manifest','source-data-readback-v1/MANIFEST.json'),
    ('observer','observe_source_data.py'),('inputs','SOURCE_DATA_INPUTS.json')]:
    path=P/relative;raw=path.read_bytes();row={'path':str(path),**pin(raw),'mode':stat.S_IMODE(path.stat().st_mode),'group':'generic_source_data'}
    source_data[label]=row;config['producer_files'].append(row)
config['source_data']=source_data;assert len(config['producer_files'])==110
write(H/'INPUTS.json',wire(config));inputs_pin=pin((H/'INPUTS.json').read_bytes())
host=json.loads((OLD/'HOST_INTERPRETER.json').read_bytes());path=Path(sys.executable).resolve(strict=True);st=path.lstat()
assert str(path)==host['path']
host.update({'expected_uid':st.st_uid,'expected_gid':st.st_gid,'expected_nlink':st.st_nlink,
    'expected_mode':stat.S_IMODE(st.st_mode),
    'physical':[st.st_dev,st.st_ino,st.st_mode,st.st_nlink,st.st_uid,st.st_gid,st.st_size,st.st_mtime_ns,st.st_ctime_ns],
    'pin':pin(path.read_bytes()),'prior_attempt':'retained private-header128 component observation',
    'prior_attempt_status':'not inherited; new fixed interpreter capture for the generic witness'})
write(H/'HOST_INTERPRETER.json',wire(host));host_pin=pin((H/'HOST_INTERPRETER.json').read_bytes())
phase_old=(OLD/'component_phase.py').read_text();outer_old=(OLD/'observe_module_build.py').read_text()
changes={'phase':[],'outer':[]};phase=phase_old;outer=outer_old
def replace(which,oldtext,newtext,count=1):
    global phase,outer
    text=phase if which=='phase' else outer
    assert text.count(oldtext)==count,(which,oldtext[:100],text.count(oldtext),count)
    text=text.replace(oldtext,newtext)
    if which=='phase':phase=text
    else:outer=text
    changes[which].append({'old':oldtext,'new':newtext,'occurrences':count})

prepare_start=phase.index('            from hepta.hia_private_header_core_contract import')
prepare_end=phase.index('            rows = []\n',prepare_start)
new_prepare='''            from hepta.hia_generic_budgeted_core_contract import project_generic_budgeted_core, PROFILE
            from tools.prepare_hia_generic_budgeted_core_requests import main as requests_main
            source_path = source / config["actual_program_source"]
            source_raw = read_bound("whole_program_source",
                {"path": str(source_path), **config["actual_program_source_pin"]})
            partition_path = source / config["actual_partition"]
            partition_raw = read_bound("whole_program_partition",
                {"path": str(partition_path), **config["actual_partition_pin"]})
            if (config["source_profile"] != PROFILE or config["input_kind"] != "hia-source"
                    or config["public_entry"] != "f0"):
                raise ValueError("explicit complete-source representation or public root differs")
            projection = project_generic_budgeted_core(source_raw, partition_raw, config["public_entry"],
                                                       input_kind=config["input_kind"])
            record["source_profile"] = PROFILE
            record["partition_pin"] = pin(partition_raw)
            record["complete_input_pin"] = pin(source_raw)
            record["public_entry"] = config["public_entry"]
            if requests_main(["--input", str(source_path), "--input-kind", config["input_kind"],
                              "--partition", str(partition_path), "--public-entry", config["public_entry"],
                              "--output", str(out / "projection")]) != 0:
                raise ValueError("ordinary whole-source request preparation failed")
            actual_projection, _ = capture(out / "projection" / "projection.json")
            actual_core, _ = capture(out / "projection" / "complete.core.json")
            requests_raw, _ = capture(out / "projection" / "requests.json")
            if actual_projection != projection.projection_bytes or actual_core != projection.canonical_core:
                raise ValueError("ordinary CLI differs from complete independent admission")
            require_pin(actual_projection, config["source_data"]["projection"])
            require_pin(actual_core, config["source_data"]["core"])
            require_pin(requests_raw, config["source_data"]["requests"])
            save_raw(out / "requests.json", requests_raw)
            requests = parse_json(requests_raw)
            projected = parse_json(actual_projection)
            if (requests["schema"] != "hepta.hia.generic-budgeted-core-requests.v1"
                    or requests["whole_core_admitted"] is not True
                    or requests["all_source_functions_projected_once"] is not True
                    or len(requests["core_relations"]) != config["expected_capacity"]["functions"]
                    or len(requests["module_requests"]) != 2
                    or [m["operations"] for m in projected["modules"]] != config["expected_capacity"]["module_operations"]
                    or sum(m["operations"] for m in projected["modules"]) != config["expected_capacity"]["ordinary_operations"]
                    or [row["module_index"] for row in requests["module_requests"]] != [0, 1]
                    or [row["public_roots"] for row in requests["module_requests"]] != [["f0"], []]
                    or [row["output_profile"] for row in requests["module_requests"]] != ["elf", "flat"]):
                raise ValueError("actual whole-program capacity request differs")
'''
replace('phase',phase[prepare_start:prepare_end],new_prepare)
replace('phase','"""Explicit private-header compiler phase; never execute the produced ELF."""',
    '"""Explicit whole-program capacity phase; never execute the produced ELF."""')
replace('phase',next(l for l in phase.splitlines() if l.startswith('INPUTS_PIN = ')),'INPUTS_PIN = '+repr(inputs_pin))
replace('phase','"hepta.private-header-module-phase.v1"','"hepta.audit.generic-budgeted-module-phase.v1"')
replace('phase','"hia_private_header_core_contract.project_private_header_compiler_core",\n                                                    "prepare_hia_private_header_core_requests.main"',
    '"hia_generic_budgeted_core_contract.project_generic_budgeted_core",\n                                                    "prepare_hia_generic_budgeted_core_requests.main"')
replace('phase','if requests["schema"] != "hepta.hia.private-header-core-requests.v1":','if requests["schema"] != "hepta.hia.generic-budgeted-core-requests.v1":')
replace('phase','the complete 128-function private-header compiler requires exactly two produced objects',
    'the complete 8262-operation witness requires exactly two produced objects')

fn_start=outer.index('def verify_private_header_author(config):\n')
fn_end=outer.index('def main():\n',fn_start)
new_author='''def verify_generic_source_data(config):
    """Read the actual complete normal author/requests/control evidence; no project import."""
    if (config["schema"] != "hepta.audit.generic-budgeted-capacity-inputs.v1"
            or config["source_profile"] != "hepta.hia.generic-budgeted-complete-modules.v1"
            or config["input_kind"] != "hia-source" or config["public_entry"] != "f0"):
        raise ValueError("explicit whole-program witness configuration differs")
    files = {}
    for name, row in config["source_data"].items():
        raw, observed = capture(Path(row["path"]))
        require_pin(raw, row)
        if observed["mode"] != row["mode"]:
            raise ValueError("normal source/data original mode differs")
        files[name] = raw
    report, readback = parse_json(files["result"]), parse_json(files["readback"])
    if (report["passed"] is not True or report["before"] != report["after"]
            or len(report["before"]) != 164 or report["forbidden_events"] or report["unexpected_project_files"]
            or any(report[key] != 0 for key in ("native_component_calls", "vm_calls", "external_assembler_calls"))
            or readback["status"] != "SOURCE_DATA_COMPLETE_ORIGINAL_READBACK_PASS"
            or readback["result"] != pin(files["result"]) or readback["members"] != 194
            or readback["zip"] != pin(files["capsule"]) or readback["manifest"] != pin(files["manifest"])
            or [row["name"] for row in report["calls"]] != ["generate", "check", "hia-requests", "hia-requests-check", "core-requests", "core-requests-check"]
            or any(row["returncode"] != 0 for row in report["calls"])
            or {key:report["tests"][key] for key in ("count","ran","failures","errors","skips")} !=
               {"count":13,"ran":13,"failures":0,"errors":0,"skips":0}):
        raise ValueError("actual normal source/data receipts differ")
    input_record = parse_json(files["inputs"])
    if len(input_record["inputs"]) != 162 or input_record["retained_files"] != 157:
        raise ValueError("complete normal source/data input inventory differs")
    input_names = set()
    for row in input_record["inputs"]:
        actual = config["source_files"][row["relative"]]
        if (row["path"] != str(Path(config["source_root"]) / row["relative"])
                or {key:actual[key] for key in ("bytes","sha256","git_blob")} != row["pin"]
                or actual["mode"] != row["mode"] or report["before"][row["path"]]["pin"] != row["pin"]):
            raise ValueError("a complete author input differs from the current fixed source")
        input_names.add(row["relative"])
    if len(input_names) != 162:
        raise ValueError("duplicate normal source/data input")
    for label in ("observer", "inputs"):
        row=config["source_data"][label]
        if report["before"][row["path"]]["pin"] != pin(files[label]):
            raise ValueError("actual normal observation code/config binding differs")
    targets={"hia":config["actual_program_source"],"partition":config["actual_partition"],
             "core":"examples/hia_capacity/generic_budgeted_8262.core.json"}
    if set(config["source_files"]) != input_names | set(targets.values()):
        raise ValueError("source closure contains an unbound generated file")
    for label,path in targets.items():
        actual, _ = capture(Path(config["source_root"]) / path)
        if (actual != files[label]
                or report["products"]["generated/" + Path(path).name] != pin(actual)
                or report["generated_after"][str(Path(config["source_root"])/path)]["pin"] != pin(actual)):
            raise ValueError("complete generated witness bytes differ")
    for label in ("projection","requests"):
        if report["products"]["hia-requests/"+label+".json"] != pin(files[label]):
            raise ValueError("complete source-bound request differs from actual preparation")
    expected={"functions":65,"ordinary_operations":8262,"module_operations":[4166,4096],
              "module_definitions":[33,32],"module_imports":[32,0],"module_function_records":[65,32],
              "complete_calls":64,"cross_module_calls":32,"output_bytes":8,"increment_modulo_u64":264160}
    if config["expected_capacity"] != expected:
        raise ValueError("the frozen whole-program witness relation differs")
    return {"actual_source_data_result":pin(files["result"]),"complete_original_readback":pin(files["readback"]),
            "source":pin(files["hia"]),"core":pin(files["core"]),"partition":pin(files["partition"]),
            "source_profile":config["source_profile"],"new_author_calls":0,
            "normal_component_production_claimed":False}


'''
replace('outer',outer[fn_start:fn_end],new_author)
replace('outer',next(l for l in outer.splitlines() if l.startswith('INPUTS_PIN = ')),'INPUTS_PIN = '+repr(inputs_pin))
replace('outer',next(l for l in outer.splitlines() if l.startswith('HOST_INTERPRETER_PIN = ')),'HOST_INTERPRETER_PIN = '+repr(host_pin))
replace('outer','"""Observe one isolated128 module experiment using retained actual components; never call the produced entry."""',
    '"""Observe one explicit whole-program capacity build; never call the produced entry."""')
replace('outer','"hepta.audit.private-header-module-build-observation.v1"','"hepta.audit.generic-budgeted-capacity-build.v1"')
replace('outer','"isolated-private-header-128-module-experiment"','"explicit-whole-program-8262-operation-witness"')
replace('outer','"normal_128_compiler_publication_created"','"normal_generic_program_publication_created"')
replace('outer','author_verification = verify_private_header_author(config)','author_verification = verify_generic_source_data(config)')
replace('outer','save_json(out / "PRIVATE_HEADER_AUTHOR.json", author_verification)',
    'save_json(out / "GENERIC_SOURCE_DATA.json", author_verification)')
for which,new,old_text in [('phase',phase,phase_old),('outer',outer,outer_old)]:
    restored=new
    for row in reversed(changes[which]):
        assert restored.count(row['new'])==row['occurrences'],row['new'][:100]
        restored=restored.replace(row['new'],row['old'])
    assert restored==old_text
    ast.parse(new)
write(H/'component_phase.py',phase.encode());write(H/'observe_module_build.py',outer.encode())
write(H/'observation_io.py',(OLD/'observation_io.py').read_bytes())
write(H/'prepare_observer_inputs.py',Path(__file__).read_bytes())
for filename in ('component_phase.py','observe_module_build.py','INPUTS.json','HOST_INTERPRETER.json','observation_io.py'):
    write(H/'retained'/filename,(OLD/filename).read_bytes())
def function(text,name):
    fn=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name==name)
    return ''.join(text.splitlines(True)[fn.lineno-1:fn.end_lineno])
for name in ('bound','capture_host_interpreter','snapshot_frozen','group_exists','wait_group','run_stage','verify_producers','verify_current_producers'):
    assert function(outer,name)==function(outer_old,name),name
outer_tail=outer_old[outer_old.rindex('    except BaseException as error:\n        result["first_exception"]'):]
phase_tail=phase_old[phase_old.index('    except BaseException as error:\n        record["first_exception"]'):]
assert outer.endswith(outer_tail) and phase.endswith(phase_tail)
observer_files=('INPUTS.json','prepare_observer_inputs.py','observation_io.py','component_phase.py','observe_module_build.py','HOST_INTERPRETER.json')
write(H/'OBSERVER_FILES.json',wire({'schema':'hepta.current-budgeted-observer-files.v1','files':{n:pin((H/n).read_bytes()) for n in observer_files}}))
for which,old_text,new_text in [('PHASE',phase_old,phase),('OBSERVER',outer_old,outer)]:
    write(H/(which+'.diff'),''.join(difflib.unified_diff(old_text.splitlines(True),new_text.splitlines(True),fromfile='retained128/'+which,tofile='generic-witness/'+which)).encode())
write(H/'REPLACEMENTS.json',wire(changes))
review={'status':'STATIC_FULL_FORWARD_INVERSE_PASS','source_files':165,'retained_source_files_exact':157,
    'retained_producer_files_exact':99,'source_data_originals':11,'producer_files':110,
    'source_candidate':config['source_candidate'],'source_tree':config['source_tree'],
    'inputs':inputs_pin,'phase':pin(phase.encode()),'outer':pin(outer.encode()),
    'old_phase':pin(phase_old.encode()),'old_outer':pin(outer_old.encode()),'io':pin((H/'observation_io.py').read_bytes()),
    'run_stage_exact':pin(function(outer,'run_stage').encode()),'phase_finally_exact':pin(phase_tail.encode()),
    'outer_finally_exact':pin(outer_tail.encode()),'limits':config['limits'],
    'native_calls':0,'attempt001_exists':(H/'attempt001').exists(),
    'expected_capacity':config['expected_capacity'],'normal_production_created':False}
write(H/'STATIC_REVIEW.json',wire(review));print(json.dumps(review,sort_keys=True))
