"""Qualify explicit canonical scalar-wrapper owned bytes on Linux x86-64.

Use a full clean exact Git checkout and fresh external output. Eight immutable
raw groups retain all 122 original cases, including 13 large boundaries; both
direct and real Selection paths execute every raw case. Seven complete callers
exercise the unchanged emitter and original re-emission/publication. The final
protocol group retains actual FFI, short-buffer and three-file custody controls.

Every native group keeps 20 wall / 10 CPU / 3 cleanup and the existing resource
caps. B0/B1/B2/component builds are not a complete B3 cold qualification. No
produced Core object is executed; no default or MCP authority is introduced.
Missing/partial child results are unknown counts, never inferred zero entries.
An archive is a byte backup and does not recreate original physical custody.
"""
from pathlib import Path
import argparse,hashlib,io,json,os,platform,re,stat,subprocess,sys,tarfile,time,traceback
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
if __package__ in {None,""}:sys.path.insert(0,str(ROOT))
EXPECTED_FIXTURES=122
EXPECTED_GROUPS=10
PROTOCOL_OBSERVATIONS=120
PROTOCOL_NATIVE_CALLS=30
TOTAL_NATIVE_ENTRIES=287
QUALIFIED_SOURCE_FILES=(
 "hepta/hia_owned_scalar_wrappers.py",
 "hepta/hia_owned_scalar_wrapper_selection.py",
 "hepta/hia_program_native.py",
 "tools/generate_hia_owned_scalar_wrappers.py",
 "tools/hia_owned_scalar_wrapper_cases.py",
 "tools/check_hia_owned_scalar_wrapper_vm.py",
 "tools/hia_owned_scalar_wrapper_native_cases.py",
 "tools/hia_owned_scalar_wrapper_native_child.py",
 "tools/qualify_hia_owned_scalar_wrappers.py",
 "tests/test_hia_owned_scalar_wrappers.py",
 "examples/hia_bootstrap/owned_scalar_wrappers.hepta",
 "experiments/hia_owned_scalar_wrappers/fixed-wrapper-cases.v1.json.gz",
 "experiments/hia_owned_scalar_wrappers/source-vm-protocol-observation.v2.json.gz",
 "tests/test_hia_owned_scalar_wrapper_native_qualification.py",
)

def digest(raw):return hashlib.sha256(raw).hexdigest()

def physical(value):
 return (value.st_dev,value.st_ino,value.st_size,value.st_mtime_ns,value.st_ctime_ns,value.st_mode)

def _require(condition,message):
 if not condition:raise ValueError(message)

def _git(*arguments):
 return subprocess.check_output(["git","--no-optional-locks","--no-replace-objects","-c","core.fsmonitor=false",*map(str,arguments)],cwd=ROOT)

def source_snapshot(expected_commit):
 """Bind every raw Git blob/mode and stable physical source identity."""
 from tools.hia_core_source_identity import _source_state,_digest_file
 _require(Path(_git("rev-parse","--show-toplevel").decode().strip()).resolve()==ROOT,
          "qualification requires its own source checkout")
 git_directory=Path(_git("rev-parse","--absolute-git-dir").decode().strip())
 common=Path(_git("rev-parse","--git-common-dir").decode().strip())
 common=(ROOT/common).resolve() if not common.is_absolute() else common.resolve()
 for directory in {git_directory,common}:
  _require(not (directory/"objects/info/alternates").exists(),"object alternates are not permitted")
  _require(not any((directory/"objects/pack").glob("*.promisor")),"promisor objects are not permitted")
 config=_git("config","--local","--list","-z").decode()
 _require(not re.search(r"(?:^|\x00)(?:extensions\.partialclone|remote\.[^\n]+\.(?:promisor|partialclonefilter))\n",config,re.I),
          "a complete non-promisor checkout is required")
 _require(not re.search(r"(?:^|\x00)(?:include(?:if\.[^\n]+)?\.path|filter\.[^\n]+)\n",config,re.I),
          "source includes and filters are not permitted")
 _require(not _git("for-each-ref","--format=%(refname)","refs/replace"),"replacement objects are forbidden")
 for directory in {git_directory,common}:
  for name in ("objects/info/http-alternates","info/grafts"):
   _require(not (directory/name).exists() and not (directory/name).is_symlink(),"alternate/grafted source forbidden")
 _git("fsck","--full","--strict","--no-reflogs")
 state=_source_state()
 _require(state["head"]==expected_commit and not state["status"],"exact clean source commit required")
 rows=[];total=0
 for name,expected_sha256 in sorted(state["files"].items()):
  path=ROOT/name;before=path.lstat();actual=_digest_file(path);after=path.lstat()
  _require(physical(before)==physical(after) and actual==expected_sha256,
           "source changed between raw Git identity and physical capture")
  rows.append((name,actual,physical(after)));total+=after.st_size
 _require(_git("rev-parse","HEAD").decode().strip()==expected_commit
          and not _git("status","--porcelain","--untracked-files=all"),
          "source changed during complete physical capture")
 _require(all(name in state["files"] for name in QUALIFIED_SOURCE_FILES),
          "all diagnostic and qualification sources must be committed members")
 return {"base_commit":expected_commit,"base_tree":state["tree"],
  "tracked_files":len(rows),"tracked_bytes":total,
  "tracked_content_sha256":digest(json.dumps(state["files"],sort_keys=True,separators=(",",":")).encode()),
  "base_physical_and_bytes_sha256":digest(json.dumps(rows,separators=(",",":")).encode()),
  "qualified_sources":{name:state["files"][name] for name in QUALIFIED_SOURCE_FILES}}

def _context(output,expected_commit):
 _require(sys.flags.optimize==0,"qualification requires enabled Python assertions")
 _require(re.fullmatch(r"[0-9a-f]{40}",expected_commit) is not None,"full lowercase commit identity required")
 output=Path(output)
 _require(output.is_absolute() and output==output.resolve(),"output must be absolute and canonical without symlinks")
 _require(output!=ROOT and ROOT not in output.parents,"output must be outside the source checkout")
 return {"output":output,"base":output/"qualification","artifacts":output/"artifacts",
         "source":ROOT,"expected_commit":expected_commit}

def save_record(context,name,value):
 path=context["base"]/name;path.parent.mkdir(parents=True,exist_ok=True)
 raw=(json.dumps(value,indent=2,sort_keys=True)+"\n").encode()
 with path.open("xb") as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
 return {"path":name,"bytes":len(raw),"sha256":digest(raw)}

def fixture_context():
 parser=argparse.ArgumentParser(description="Freeze original fixtures before any native execution")
 parser.add_argument("--output",required=True);parser.add_argument("--expected-commit",required=True)
 args=parser.parse_args();context=_context(args.output,args.expected_commit)
 _require(context["base"].is_dir() and not (context["base"]/"plan.json").exists(),
          "fixture preparation requires a fresh qualification directory")
 return context

def native_child_context():
 parser=argparse.ArgumentParser(description="One bounded native diagnostic group")
 parser.add_argument("group");parser.add_argument("output");parser.add_argument("expected_commit")
 args=parser.parse_args();context=_context(args.output,args.expected_commit)
 record=json.loads((context["base"]/"run-start.json").read_bytes())
 _require(record["source_before"]["base_commit"]==args.expected_commit
          and record["source_root"]==str(ROOT) and record["expected_commit"]==args.expected_commit,
          "native child source must match the parent binding")
 _require(_git("rev-parse","HEAD").decode().strip()==args.expected_commit,"native child commit drift")
 _require(record["plan_sha256"]==digest((context["base"]/"plan.json").read_bytes())
          and record["diagnostic_child_sha256"]==digest((ROOT/"tools/hia_owned_scalar_wrapper_native_child.py").read_bytes()),
          "native child plan or implementation drift")
 return context

def _prepare(context):
 from hepta.clang_capture import run_bounded
 from hepta.hia_agent_assembly import render_assembly
 from tools.generate_hia_owned_scalar_wrappers import document
 from tools.hia_selfhost_contract import validated_snapshot
 before=source_snapshot(context["expected_commit"]);_,contract_sources=validated_snapshot()
 value=document();rendered=render_assembly(value).encode()
 _require(rendered==(ROOT/"examples/hia_bootstrap/owned_scalar_wrappers.hepta").read_bytes(),
          "generator and committed HIA differ")
 functions=value["functions"];blocks=[block for fn in functions for block in fn["blocks"]]
 counts={"functions":len(functions),"blocks":len(blocks),
  "operations":sum(len(block["ops"]) for block in blocks),
  "operations_and_terminators":sum(len(block["ops"])+1 for block in blocks),
  "max_blocks_per_function":max(len(fn["blocks"]) for fn in functions),
  "max_function_parameters":max(len(fn["params"]) for fn in functions),
  "max_block_parameters":max(len(block["params"]) for block in blocks),"source_bytes":len(rendered)}
 _require(counts["functions"]<=128 and counts["blocks"]<=1536 and counts["operations_and_terminators"]<=8192
          and counts["max_blocks_per_function"]<=256 and counts["max_function_parameters"]<=16
          and counts["max_block_parameters"]<=16 and len(rendered)<=1<<20,"retained compiler capacity exceeded")
 storage={"schema":"hepta.hia.owned-scalar-wrappers-qualification-storage.v1","source_root":str(ROOT),
  "output_root":str(context["output"]),"expected_commit":context["expected_commit"],"source_before":before,
  "generated_module_counts":counts,
  "support_source_snapshot_sha256":digest(json.dumps(contract_sources,sort_keys=True,separators=(",",":")).encode()),
  "fresh_output":True,"original_locations_retained":True,"archives_are_backup_not_physical_owner":True,
  "fixture_preparation_guard":{"wall_seconds":30,"cleanup_seconds":3,"new_source_only_guard_not_original_native_budget":True}}
 save_record(context,"remote-storage-plan.json",storage)
 started=time.monotonic();record={"status":"STARTED","source_before":before}
 try:
  child=run_bounded([sys.executable,"-B",str(ROOT/"tools/hia_owned_scalar_wrapper_native_cases.py"),
   "--output",str(context["output"]),"--expected-commit",context["expected_commit"]],
   cwd=ROOT,timeout=30,stdout_limit=1<<20,stderr_limit=1<<20)
  for name,raw in (("stdout",child.raw_stdout),("stderr",child.raw_stderr)):
   with (context["base"]/("fixture-preparation."+name+".log")).open("xb") as stream:
    stream.write(raw);stream.flush();os.fsync(stream.fileno())
  _require(child.returncode==0,"fixture preparation did not complete")
  record.update(status="FIXTURE_PREPARATION_COMPLETED",returncode=child.returncode,
                stdout_sha256=digest(child.raw_stdout),stderr_sha256=digest(child.raw_stderr))
 except BaseException as error:
  record.update(status="FAILED",error_type=type(error).__name__,error=str(error))
  capture=getattr(error,"capture",None)
  if capture is not None:
   record["returncode"]=capture.returncode
   for name in ("stdout","stderr"):
    path=context["base"]/("fixture-preparation."+name+".log")
    if not path.exists():path.write_bytes(getattr(capture,name))
  raise
 finally:
  record["wall_seconds"]=time.monotonic()-started
  try:
   after=source_snapshot(context["expected_commit"]);record["source_after"]=after
   _require(before==after,"source changed while preparing fixtures")
  except BaseException as error:
   record.update(status="FAILED",source_after_error_type=type(error).__name__,source_after_error=str(error));raise
  finally:save_record(context,"fixture-preparation-owner.json",record)

def main(argv=None):
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument("--expected-commit",required=True);parser.add_argument("--output",required=True)
 args=parser.parse_args(argv);os.umask(0o077)
 os.environ["GIT_NO_LAZY_FETCH"]="1";os.environ["GIT_OPTIONAL_LOCKS"]="0";os.environ["PYTHONDONTWRITEBYTECODE"]="1"
 os.environ["GIT_CONFIG_NOSYSTEM"]="1";os.environ["GIT_CONFIG_GLOBAL"]=os.devnull
 _require(sys.platform=="linux" and platform.machine().lower() in {"x86_64","amd64"},"Linux x86-64 required")
 _require(not any(key.startswith("HEPTA_HIA_") for key in os.environ),
          "inherited HIA selector configuration is forbidden")
 for key in ("GIT_DIR","GIT_WORK_TREE","GIT_COMMON_DIR","GIT_OBJECT_DIRECTORY","GIT_ALTERNATE_OBJECT_DIRECTORIES",
             "GIT_CONFIG","GIT_CONFIG_COUNT","GIT_REPLACE_REF_BASE"):
  _require(key not in os.environ,"inherited Git source override forbidden")
 context=_context(args.output,args.expected_commit);source_snapshot(context["expected_commit"])
 context["output"].mkdir(mode=0o700);context["base"].mkdir(mode=0o700)
 _prepare(context);_execute(context)




def _validate_plan(context,plan):
 from tools import hia_owned_scalar_wrapper_native_cases as cases
 from tools import hia_owned_scalar_wrapper_cases as retained
 _require(plan["schema"]==cases.SCHEMA and plan["status"]=="FIXED_BEFORE_NATIVE_EXECUTION",
          "fixed native wrapper plan required")
 _require(plan["base_commit"]==context["expected_commit"] and plan["raw_cases"]==122
          and plan["raw_modes"]==["direct","selection"] and plan["whole_callers"]==7,
          "complete original input/caller domain required")
 _require(plan["limits"]==cases.LIMITS and plan["protocol"]==cases.protocol_plan(),
          "original native limits or predeclared protocol changed")
 _require(plan["retained_large_native_cases"]==list(cases.LARGE_LABELS)
          and plan["original_ast"]==cases.ORIGINAL_AST,"large cases or original AST identity changed")
 groups=plan["groups"]
 _require(len(groups)==EXPECTED_GROUPS and plan["total_native_entries"]==TOTAL_NATIVE_ENTRIES
          and sum(row["native_entries"] for row in groups)==TOTAL_NATIVE_ENTRIES
          and plan["total_observations"]==sum(row["observations"] for row in groups)==371,
          "full native and observation denominators differ")
 _require([row["group"] for row in groups]==[name for name,_ in cases.RAW_GROUPS]+[
           "whole-emitters","protocol-and-custody"],"fixed group order changed")
 original=retained.load_frozen()["cases"]
 frozen=plan["retained_fixture"];raw=(context["base"]/frozen["path"]).read_bytes()
 _require(raw==retained.fixture_path().read_bytes() and digest(raw)==retained.FIXTURE_SHA256
          and len(raw)==frozen["bytes"] and digest(raw)==frozen["sha256"],
          "the complete original 122-row fixture bytes changed")
 for group,(name,count) in zip(groups[:8],cases.RAW_GROUPS,strict=True):
  subset=[row for row in original if row["group"]==name]
  labels=[row["label"]+"/"+mode for row in subset for mode in ("direct","selection")]
  raw=(context["base"]/group["path"]).read_bytes()
  _require(raw==cases.wire(subset) and digest(raw)==group["sha256"] and len(raw)==group["bytes"]
           and group["cases"]==count and group["native_entries"]==group["observations"]==2*count
           and group["native_entry_labels"]==group["observation_labels"]==labels,
           "a fixed raw group was changed or reduced")
 whole=groups[-2];raw=(context["base"]/whole["path"]).read_bytes();rows=json.loads(raw)
 _require(len(raw)==whole["bytes"] and digest(raw)==whole["sha256"]
          and tuple(row["label"] for row in rows)==cases.WHOLE_LABELS
          and whole["cases"]==whole["observations"]==7 and whole["native_entries"]==13,
          "all complete original caller cases required")
 labels=["whole/"+row["label"]+"/"+mode for row in rows
         for mode in (("emit","reemit") if row["label"]!="too-many-entrypoints" else ("emit",))]
 _require(whole["native_entry_labels"]==labels
          and whole["observation_labels"]==["whole/"+row["label"] for row in rows],
          "complete caller observation labels differ")
 protocol=groups[-1]
 _require(protocol["native_entries"]==PROTOCOL_NATIVE_CALLS
          and protocol["observations"]==PROTOCOL_OBSERVATIONS
          and protocol["native_entry_labels"]==plan["protocol"]["native_entry_labels"]
          and protocol["observation_labels"]==plan["protocol"]["observations"],
          "complete protocol/custody controls required")

def _read_record(path):
 return json.loads(path.read_bytes())

def _check_file(folder,item):
 name=item["path"]
 _require(type(name) is str and Path(name).name==name,"one owned filename required")
 path=folder/name
 _require(not path.is_symlink() and path.is_file(),"ordinary original call file required")
 before=path.lstat();raw=path.read_bytes();after=path.lstat()
 _require(physical(before)==physical(after) and len(raw)==item["bytes"]
          and digest(raw)==item["sha256"],"complete captured output bytes differ")
 return raw

def _verify_group_records(context,out,group,plan,result,observations):
 from dataclasses import fields
 from hepta import hia_owned_scalar_wrappers as owned
 from tools import hia_owned_scalar_wrapper_native_cases as cases
 from tools.hia_owned_scalar_wrapper_native_child import observables
 spec=next(row for row in plan["groups"] if row["group"]==group)
 _require([row["label"] for row in observations]==spec["observation_labels"],
          "full original observation order differs")
 native_raw=_check_file(out,result["native_calls"])
 calls=[json.loads(line) for line in native_raw.splitlines()]
 _require(len(calls)==spec["native_entries"] and [row["label"] for row in calls]==spec["native_entry_labels"],
          "full actual FFI entry order differs")
 manifest=_read_record(context["artifacts"]/"build/manifest.json")
 main_pin=digest((context["artifacts"]/"build/manifest.json").read_bytes())
 copied_pin=digest(cases.wire({**manifest,"image_path":"image.bin"}))
 source=(ROOT/"examples/hia_bootstrap/owned_scalar_wrappers.hepta").read_bytes()
 image=(context["artifacts"]/"build"/manifest["image_path"]).read_bytes()
 raw_inputs={}
 if spec["kind"]=="raw":
  fixtures=_read_record(context["base"]/spec["path"])
  raw_inputs={row["label"]+"/"+mode:(bytes.fromhex(row["input_hex"]),row["base_offset"])
              for row in fixtures for mode in ("direct","selection")}
 elif spec["kind"]=="whole":
  fixtures=_read_record(context["base"]/spec["path"])
  raw_inputs={"whole/"+row["label"]+"/"+mode:(bytes.fromhex(row["input_hex"]),row["wrapper_base"])
              for row in fixtures for mode in (("emit","reemit") if row["native_entries"]==2 else ("emit",))}
 else:
  fixture=_read_record(context["base"]/"fixtures/ordinary.json")[0]
  raw=bytes.fromhex(fixture["input_hex"])
  raw_inputs={label:(raw,0 if label.startswith("protocol/abi/") else fixture["base_offset"])
              for label in spec["native_entry_labels"]}
 states={};tags=set()
 for index,call in enumerate(calls):
  folder=out/"calls"/("call-"+str(index).zfill(4))
  _require(call["index"]==index and call["entry_attempted"] is True and call["return_observed"] is True
           and type(call["returned_u64"]) is int and 0<=call["returned_u64"]<=0xffffffff
           and call["input_unchanged"] is True,"actual FFI completion or input check missing")
  _require(_read_record(folder/"entry-result.json")==call,"raw entry result and journal differ")
  start=_read_record(folder/"entry-start.json")
  _require(start["entry_attempted"] is False and start["return_observed"] is False
           and all(start[key]==call[key] for key in ("index","label","input","base_offset",
                   "state_bytes","arena_bytes","loaded_before","state_before_sha256","arena_before_sha256")),
           "original pre-entry handoff differs")
  raw=_check_file(folder,call["input"]);expected,base=raw_inputs[call["label"]]
  _require(raw==expected and call["base_offset"]==base,"actual original FFI input/base differs")
  state=_check_file(folder,call["state"]);arena=_check_file(folder,call["arena"])
  _require(len(state)==call["state_bytes"] and len(arena)==call["arena_bytes"],"actual FFI extents differ")
  states[index]=(state,raw)
  loaded=call["loaded_before"]
  _require(loaded==call["loaded_after_before_test_mutation"]
           and loaded["loaded_bytes"]==len(image) and loaded["loaded_sha256"]==digest(image)
           and loaded["mapping_permissions"].startswith("r-x") and "w" not in loaded["mapping_permissions"]
           and loaded["entry_address_equals_mapping"] is True
           and (loaded["pointer_bits"],loaded["size_t_bits"],loaded["byteorder"])==(64,64,"little"),
           "original real FFI address/RX/loaded bytes differ")
  expected_pin=copied_pin if call["label"].startswith(("protocol/file/","protocol/file-error/","protocol/loaded/")) else main_pin
  _require(loaded["identity"]=={"manifest_sha256":expected_pin,"source_sha256":digest(source),
                                "image_sha256":digest(image)},"actual selection identity differs")
  if "same_call_tag" in call:
   _require(len(call["same_call_tag"])==32 and call["same_call_tag"] not in tags,"same-call tag repeated")
   tags.add(call["same_call_tag"])

 def decode_call(index,declared=None):
  state,raw=states[index];call=calls[index]
  binding=owned.Binding.create(raw,source,bytes.fromhex(call["same_call_tag"]),
      base_offset=call["base_offset"],image=image,observation="native-image")
  if declared is not None:
   expected={field.name:getattr(binding,field.name) for field in fields(binding)}
   expected["challenge"]=binding.challenge.hex()
   _require(declared==expected,"complete returned binding tuple differs")
  binding.check_bytes(raw,source,image)
  return owned.decode_batch(state,call["returned_u64"],binding)
 if spec["kind"]=="raw":
  wanted={row["label"]+"/"+mode:row for row in fixtures for mode in ("direct","selection")}
  for observation in observations:
   fixture=wanted[observation["label"]];index=observation["native_call_index"]
   _require(type(index) is int and 0<=index<len(calls) and calls[index]["label"]==observation["label"],
            "raw observation names another native call")
   batch=decode_call(index,observation["binding"]);actual=observables(batch)
   _require(actual==fixture["reference"]==observation["observables"]
            and observation["reference_sha256"]==fixture["reference_sha256"],
            "parent full byte/symbol/relocation/export/error/prefix tuple differs")
 elif spec["kind"]=="whole":
  cursor=0
  for fixture,observation in zip(fixtures,observations,strict=True):
   count=fixture["native_entries"];indices=list(range(cursor,cursor+count));cursor+=count
   _require(observation["native_call_indices"]==indices and observation["exception"]==fixture["exception"]
            and observation["core_sha256"]==fixture["core_sha256"]
            and observation["original_whole_emitter_behavior_equal"] is True,
            "complete caller or original first refusal differs")
   for index in indices:
    batch=decode_call(index)
    _require(observables(batch)==fixture["raw_wrapper_reference"],
             "real caller owned wrapper prefix differs from independent original wrapper")
   if fixture["exception"] is None:
    expected_path=context["base"]/fixture["original_object"]["path"]
    expected=expected_path.read_bytes()
    _require(not expected_path.is_symlink() and len(expected)==fixture["original_object"]["bytes"]
             and digest(expected)==fixture["original_object"]["sha256"]==fixture["object_sha256"],
             "original emitted object reference changed")
    actual_path=out/(fixture["label"]+".o");before=actual_path.lstat();actual=actual_path.read_bytes()
    _require(not actual_path.is_symlink() and physical(before)==physical(actual_path.lstat())
             and actual==expected and observation["published"]=={
              "file":actual_path.name,"bytes":len(expected),"sha256":digest(expected)}
             and observation["re_emission_performed"] is True
             and observation["re_emission_publication_equal"] is True
             and observation["implementation_sha256"]!=fixture["original_implementation_sha256"],
             "original re-emission/published object or selected implementation differs")
   else:
    _require(fixture["label"]=="too-many-entrypoints" and count==1
             and observation["published"] is None and observation["implementation_sha256"] is None
             and observation["re_emission_performed"] is False
             and observation["re_emission_publication_equal"] is False,
             "original final export-count refusal was bypassed")
 else:
  positive=observations[0]
  _require(positive["native_call_index"]==0 and positive["native_entries"]==1,
           "protocol baseline must be the first actual entry")
  batch=decode_call(0,positive["binding"])
  _require(observables(batch)==fixture["reference"]==positive["observables"],
           "protocol positive frame differs from retained reference")
  call_by_label={call["label"]:call for call in calls}
  for observation in observations[1:]:
   label=observation["label"]
   _require(observation["native_entries"]==(1 if label in call_by_label else 0),
            "a protocol observation changed the planned FFI count")
   if label.startswith("protocol/abi/"):
    index=observation["native_call_index"];call=calls[index];folder=out/"calls"/("call-"+str(index).zfill(4))
    _require(call["label"]==label and call["returned_u64"]==owned.ABI
             and observation["returned_u32"]==owned.ABI
             and observation["all_guards_unchanged"] is True
             and observation["input_and_arena_unchanged"] is True,
             "raw ABI result or original guards differ")
    guarded=observation["guarded_allocations"]
    for role,expected_body in (("input",states[index][1]),("state",states[index][0]),
                               ("arena",_check_file(folder,call["arena"]))):
     raw_guarded=_check_file(folder,guarded[role])
     _require(raw_guarded[:16]==b"\xa7"*16 and raw_guarded[-16:]==b"\x7a"*16
              and raw_guarded[16:-16]==expected_body,"actual complete guarded allocation differs")
    _require(not any(_check_file(folder,call["arena"])),"refused ABI changed zero arena")
    early=label.rsplit("/",1)[-1] in ("short-state-255","short-arena-127","invalid-base","invalid-budget")
    _require(observation["early_all_allocations_unchanged"] is early
             and observation["late_prefix_outside_trailer_unchanged"] is (not early),
             "early versus late ABI write boundary differs")
    if early:
     _require(digest(states[index][0])==call["state_before_sha256"],
              "early ABI refusal changed state bytes")
    else:
     _require(not any(states[index][0][:-owned.RESULT_BYTES]),
              "late ABI refusal wrote outside its owned result trailer")
   else:
    if label.startswith("protocol/profile/"):
     expected_type="hepta.hia_owned_scalar_wrapper_selection.WrapperProfileRejected"
    elif label=="protocol/clean-exception":
     expected_type="builtins.RuntimeError"
    elif label.startswith("protocol/file/") and label.endswith("/symlink"):
     expected_type="builtins.OSError"
    else:
     expected_type="hepta.hia_owned_scalar_wrappers.WrapperProtocolError"
    _require(observation["expected_rejection"]["type"]==expected_type,
             "protocol refusal type or first rejection differs")
 return {"status":"COMPLETE_PARENT_TUPLES_RECONCILED","native_entries":len(calls),
         "observations":len(observations),"full_entry_labels":True,"full_caller_and_effect_tuples":True}


def _archive(context,record):
 entries=[]
 for root,prefix in ((context["base"],"qualification"),(context["artifacts"],"native-artifacts")):
  for path in sorted(root.rglob("*")):
   if "__pycache__" not in path.parts and (path.is_file() or path.is_symlink()):
    entries.append((path,prefix+"/"+str(path.relative_to(root))))
 entries.extend((ROOT/name,"qualified-source/"+name) for name in QUALIFIED_SOURCE_FILES)
 archive=context["output"]/"owned-scalar-wrappers-qualification.private.tar.gz"
 manifest=[]
 with archive.open("xb") as rawout:
  with tarfile.open(fileobj=rawout,mode="w:gz") as tar:
   for path,name in entries:
    before=path.lstat()
    info=tarfile.TarInfo(name);info.mode=0o600;info.mtime=0
    if path.is_symlink():
     target=os.readlink(path);raw=os.fsencode(target);kind="symlink"
     info.type=tarfile.SYMTYPE;info.linkname=target
     tar.addfile(info)
    else:
     _require(stat.S_ISREG(before.st_mode),"archive source is not an ordinary captured file")
     raw=path.read_bytes();kind="file";info.size=len(raw)
     tar.addfile(info,io.BytesIO(raw))
    _require(physical(before)==physical(path.lstat()),"archive source changed while reading")
    manifest.append({"path":name,"kind":kind,"bytes":len(raw),"sha256":digest(raw),
                     "original_physical":physical(before)})
   document={"schema":"hepta.hia.owned-wrapper-native-archive.v1","payloads":manifest,
             "symlink_payload":"exact os.readlink bytes; no target is followed by archive verification",
             "scope":"byte backup only; extraction does not restore admitted original physical custody"}
   blob=(json.dumps(document,sort_keys=True,indent=2)+"\n").encode()
   info=tarfile.TarInfo("ARCHIVE_CONTENTS.json");info.size=len(blob);info.mode=0o600;info.mtime=0
   tar.addfile(info,io.BytesIO(blob))
  rawout.flush();os.fsync(rawout.fileno())
 with tarfile.open(archive,"r:gz") as tar:
  members=tar.getmembers()
  _require(len(members)==len(manifest)+1 and len({m.name for m in members})==len(members),
           "archive member inventory differs")
  _require(tar.extractfile("ARCHIVE_CONTENTS.json").read()==blob,"archive manifest differs")
  for item in manifest:
   member=tar.getmember(item["path"])
   if item["kind"]=="symlink":
    _require(member.issym(),"archived symlink type changed")
    raw=os.fsencode(member.linkname)
   else:
    _require(member.isfile(),"archived ordinary file type changed")
    raw=tar.extractfile(member).read()
   _require(len(raw)==item["bytes"] and digest(raw)==item["sha256"],"archive payload differs")
 receipt={"status":"ARCHIVE_CONTENTS_VERIFIED","path":str(archive),"bytes":archive.stat().st_size,
          "sha256":digest(archive.read_bytes()),"entries":len(manifest)+1,
          "manifest_bytes":len(blob),"manifest_sha256":digest(blob),
          "checks_status":record["status"],"is_backup_not_original_physical_owner":True}
 save_record(context,"retention.json",receipt)
 print(json.dumps(receipt,sort_keys=True),flush=True)
 return receipt

def _execute(context):
 BASE,ARTIFACTS,SOURCE=context['base'],context['artifacts'],context['source']
 save=lambda name,value:save_record(context,name,value)
 snapshot=lambda:source_snapshot(context['expected_commit'])
 from tools.qualify_hia_selfhost import build_seed,compile_stage,SOURCE as COMPILER_SOURCE
 from hepta.clang_capture import run_bounded
 os.umask(0o077)
 assert not any(k.startswith('HEPTA_HIA_') and k.endswith('_MANIFEST') for k in os.environ)
 before=snapshot()
 plan=json.loads((BASE/'plan.json').read_bytes())
 _validate_plan(context,plan)
 assert not (BASE/'run-start.json').exists()
 ARTIFACTS.mkdir(mode=0o700)
 folder=ARTIFACTS/'build';folder.mkdir(mode=0o700)
 record={'status':'STARTED','source_root':str(SOURCE),'expected_commit':context['expected_commit'],'source_before':before,'plan_sha256':digest((BASE/'plan.json').read_bytes()),
  'storage_plan_sha256':digest((BASE/'remote-storage-plan.json').read_bytes()),
  'runner_sha256':digest(Path(__file__).read_bytes()),'diagnostic_child_sha256':digest((ROOT/'tools/hia_owned_scalar_wrapper_native_child.py').read_bytes()),
  'stages':[],'groups':[],'no_timeout_retry':True,'native_diagnostic_pass':False,
  'planned_component_native_entries':TOTAL_NATIVE_ENTRIES,'missing_child_results_are_unknown':True,
  'target_object_entries':0,'four_build_stages_are_not_full_B3_cold':True,
  'runtime':{'python_version':sys.version,'python_executable':str(Path(sys.executable).resolve()),
   'platform':platform.platform(),'machine':platform.machine(),'TMPDIR':os.environ.get('TMPDIR')}}
 save('run-start.json',record)
 start=time.monotonic()
 def artifact_identity():
  out={}
  for p in sorted(folder.rglob('*')):
   if not p.is_file():continue
   before=p.lstat();raw=p.read_bytes();after=p.lstat()
   assert not p.is_symlink() and physical(before)==physical(after)
   out[str(p.relative_to(folder))]={'bytes':len(raw),'sha256':digest(raw),'physical':physical(after)}
  return out
 def record_stage(name,image,receipt_name):
  row={'stage':name,'image_path':str(image.relative_to(ARTIFACTS)),'image_bytes':image.stat().st_size,
       'image_sha256':digest(image.read_bytes()),'receipt_sha256':digest((folder/receipt_name).read_bytes())}
  record['stages'].append(row);save('stages/'+name+'.json',row);print(json.dumps(row),flush=True)
 try:
  seed,_=build_seed(folder);record_stage('B0',seed,'B0.receipt.json')
  source=COMPILER_SOURCE.read_bytes()
  first,_=compile_stage(folder,'B1',seed,source,image_format='seed-shared');record_stage('B1',first,'B1.receipt.json')
  compiler,_=compile_stage(folder,'B2',first,source);record_stage('B2',compiler,'B2.receipt.json')
  assert first.read_bytes()==compiler.read_bytes();record['B1_equals_B2']=True
  raw_source=(SOURCE/'examples/hia_bootstrap/owned_scalar_wrappers.hepta').read_bytes()
  image,receipt=compile_stage(folder,'owned-scalar-wrappers',compiler,raw_source)
  assert receipt['forbidden_compiler_modules_loaded']==[]
  record_stage('owned-scalar-wrappers',image,'owned-scalar-wrappers.receipt.json')
  from hepta.hia_owned_scalar_wrappers import IMAGE_SCHEMA
  manifest={'schema':IMAGE_SCHEMA,'source_sha256':digest(raw_source),'image_path':image.name,
            'image_sha256':digest(image.read_bytes()),'compiler_sha256':digest(compiler.read_bytes())}
  with (folder/'manifest.json').open('x') as stream:
   json.dump(manifest,stream,indent=2,sort_keys=True);stream.write('\n');stream.flush();os.fsync(stream.fileno())
  record['manifest_sha256']=digest((folder/'manifest.json').read_bytes())
  built_identity=artifact_identity();record['build_artifacts']=built_identity
  save('build-complete.json',record)
  for group in [r['group'] for r in plan['groups']]:
   out=BASE/'groups'/group;out.mkdir(mode=0o700,parents=True)
   group_record={'group':group,'status':'STARTED','wall_seconds':20,'cleanup_seconds':3,
                 'runner_sha256':record['diagnostic_child_sha256']}
   save('groups/'+group+'/owner-start.json',group_record)
   child=None;started=time.monotonic()
   try:
    child=run_bounded([sys.executable,'-B',str(ROOT/'tools/hia_owned_scalar_wrapper_native_child.py'),group,
                      str(context['output']),context['expected_commit']],
                      cwd=BASE,timeout=20,stdout_limit=1<<20,stderr_limit=1<<20)
    for stream_name,raw in (('stdout',child.raw_stdout),('stderr',child.raw_stderr)):
     assert type(raw) is bytes
     with (out/(stream_name+'.log')).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    assert child.returncode==0,(group,child.returncode,child.stderr)
    result_path=out/'result.json';result=json.loads(result_path.read_bytes())
    assert result['status']=='NATIVE_OWNED_WRAPPER_GROUP_PASS' and result['group']==group
    assert result['manifest_sha256']==record['manifest_sha256']
    assert result['limits']==plan['limits'] and result['target_object_entries']==0
    assert result['runner_sha256']==record['diagnostic_child_sha256']
    assert result['plan_sha256']==record['plan_sha256']
    assert result['source_sha256']==manifest['source_sha256'] and result['image_sha256']==manifest['image_sha256']
    assert result['real_source_resource']==str(SOURCE/'examples/hia_bootstrap/owned_scalar_wrappers.hepta')
    assert result['loaded_before']==result['loaded_after']
    loaded=result['loaded_before']
    assert loaded['loaded_bytes']==image.stat().st_size and loaded['loaded_sha256']==manifest['image_sha256']
    assert loaded['mapping_permissions'].startswith('r-x') and 'w' not in loaded['mapping_permissions']
    assert loaded['entry_address_equals_mapping'] is True
    assert (loaded['pointer_bits'],loaded['size_t_bits'],loaded['byteorder'])==(64,64,'little')
    assert loaded['identity']=={'manifest_sha256':record['manifest_sha256'],
      'source_sha256':manifest['source_sha256'],'image_sha256':manifest['image_sha256']}
    assert result['immutable_input_unchanged_checks']==result['native_entry_returns']==result['native_entry_attempts']
    raw=(out/'observations.jsonl').read_bytes()
    assert digest(raw)==result['observation_log']['sha256'] and len(raw)==result['observation_log']['bytes']
    observations=[json.loads(line) for line in raw.splitlines()]
    assert len(observations)==result['observations'] and observations
    wanted=next(row for row in plan['groups'] if row['group']==group)
    assert result['observations']==wanted['observations']
    assert result['native_entry_returns']==wanted['native_entries']
    assert result['native_entry_labels']==wanted['native_entry_labels']
    reconciliation=_verify_group_records(context,out,group,plan,result,observations)
    try:os.waitpid(-1,os.WNOHANG)
    except ChildProcessError:no_children=True
    else:raise AssertionError('waitable/live direct child after run_bounded')
    assert artifact_identity()==built_identity
    assert digest((ROOT/'tools/hia_owned_scalar_wrapper_native_child.py').read_bytes())==record['diagnostic_child_sha256']
    group_record.update(status='NATIVE_GROUP_OWNER_PASS',returncode=child.returncode,
      elapsed_seconds=time.monotonic()-started,direct_children_ECHILD=no_children,
      cleanup_boundary='original run_bounded process-group signal plus direct leader reap; not MCP worker ownership',
      stdout_bytes=len(child.raw_stdout),stdout_sha256=digest(child.raw_stdout),
      stderr_bytes=len(child.raw_stderr),stderr_sha256=digest(child.raw_stderr),
      result_sha256=digest(result_path.read_bytes()),parent_tuple_reconciliation=reconciliation,result=result)
   except BaseException as error:
    group_record.update(status='FAILED',error_type=type(error).__name__,error=str(error),
                        elapsed_seconds=time.monotonic()-started)
    capture=getattr(error,'capture',None)
    if capture is not None:
     group_record['capture_error']=getattr(error,'capture_error',None)
     group_record['returncode']=capture.returncode
     for stream_name in ('stdout','stderr'):
      path=out/(stream_name+'.log')
      if not path.exists():path.write_bytes(getattr(capture,stream_name))
    raise
   finally:
    record['groups'].append(group_record);save('groups/'+group+'/owner-result.json',group_record)
    print(json.dumps({k:v for k,v in group_record.items() if k!='result'}),flush=True)
  assert len(record['groups'])==EXPECTED_GROUPS and all(g['status']=='NATIVE_GROUP_OWNER_PASS' for g in record['groups'])
  assert sum(g['result']['native_entry_returns'] for g in record['groups'])==TOTAL_NATIVE_ENTRIES
  record['native_diagnostic_pass']=True
 except BaseException as error:
  record.update(status='FAILED',error_type=type(error).__name__,error=str(error))
  traceback.print_exc()
 finally:
  record['wall_seconds']=time.monotonic()-start
  try:
   after=snapshot();record['source_after']=after;record['source_before_after_equal']=before==after
   assert before==after
   if 'built_identity' in locals():
    record['build_artifacts_after']=artifact_identity();assert record['build_artifacts_after']==built_identity
   if record['status']=='STARTED':
    assert record['native_diagnostic_pass'];record['status']='OWNED_SCALAR_WRAPPERS_NATIVE_CHECKS_PASS'
  except BaseException as error:
   record.update(status='FAILED',source_after_error_type=type(error).__name__,source_after_error=str(error))
  save('result.json',record)
  print(json.dumps({'status':record['status'],'stages':len(record['stages']),'groups':len(record['groups']),
                    'observed_completed_native_entries_lower_bound':sum(g.get('result',{}).get('native_entry_returns',0) for g in record['groups']),
                    'complete_native_denominator_confirmed':record['native_diagnostic_pass'],
                    'source_before_after_equal':record.get('source_before_after_equal')}),flush=True)
  retention=_archive(context,record)
 if record['status']!='OWNED_SCALAR_WRAPPERS_NATIVE_CHECKS_PASS':raise SystemExit(1)
 _require(retention['status']=='ARCHIVE_CONTENTS_VERIFIED',"complete verified archive required")
 final_source=snapshot()
 _require(final_source==before,"source changed during original evidence preservation")
 completion={"schema":"hepta.hia.owned-wrapper-native-completion.v1",
  "status":"OWNED_SCALAR_WRAPPERS_NATIVE_QUALIFICATION_PASS",
  "expected_commit":context["expected_commit"],"groups":EXPECTED_GROUPS,
  "component_native_entries":TOTAL_NATIVE_ENTRIES,"observations":371,
  "checks_result_sha256":digest((BASE/"result.json").read_bytes()),
  "archive_sha256":retention["sha256"],"archive_bytes":retention["bytes"],
  "source_after_archive":final_source,"source_before_after_archive_equal":True,
  "owner_success_required":True,"target_object_entries":0}
 save("completion.json",completion);print(json.dumps(completion,sort_keys=True),flush=True)


if __name__=='__main__':
 main()
