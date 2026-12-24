"""A separate private two-owner profile. Original current G3 and Word64 unchanged."""
from pathlib import Path
import re,subprocess
HERE=Path(__file__).resolve().parent
PROFILE="hia.explicit-current-G3-word64-effect-subset-pair.v1"
SELECTION_SCHEMA="hepta.audit.current-G3-word64-effect-pair-selection.v1"
REQUEST_SCHEMA="hepta.audit.current-G3-word64-effect-pair-request.v1"
CHILD_SCHEMA="hepta.audit.current-G3-word64-effect-pair-child.v1"
REPORT_SCHEMA="hepta.audit.current-G3-word64-effect-pair-consumer.v1"
STATUS="CURRENT_G3_WORD64_EFFECT_PAIR_COMPLETE_CONSUMER_COMPILED_UNEXECUTED"
ROLE_KEYS=("frontend","object")
ROLE_PINS={"frontend":"9fd7ba83508cf960d1debbd0025fc6a9f3497c973d1f31703ee4a35cf7e625c6","object":"11bdd82f3d4d0463947ec23dc2afe7dccc82bcce5eb213e251142ada416847e1"}
META_PIN="976aa4bf1638071dc5582d2db8b993e0c4e246b78ff6c85d00203a383b3b4def"
SOURCE_FILES=("README.md","pair_admission.py","run_pair_consumer.py","frontend.hepta","object.hepta","sources.json","source_controls.py")
EXTRA_BINDINGS=("word64_driver_source_map_sha256","current_g3_selection_sha256","frontend_report_sha256","object_report_sha256","pair_source_metadata_sha256")
def original():
 from experiments.hia_word64_consumers import word64_admission as w
 return w
def current():return original().current()
def sibling(name):return original().sibling(name)
def snapshot(selection,observer):
 a=current();w=original()
 old,captures=w.snapshot(selection,observer)
 tree=a.EvidenceTree(HERE,selection)
 a.require(set(tree.files)==set(SOURCE_FILES),"closed complete paired driver source inventory required")
 files=tuple(selection.capture_file(HERE/name,a.LIMIT) for name in SOURCE_FILES)
 raw=observer.canonical({"schema":"hepta.audit.current-G3-word64-effect-pair-source-map.v1","root":str(HERE),"original_word64_source_map_sha256":a.digest(old),"files":{str(x.path.relative_to(HERE)):{"bytes":len(x.raw),"sha256":a.digest(x.raw)} for x in files}})
 return raw,(*captures,*files,tree)
def current_sources(selection):
 a=current();sources={r:selection.capture_file(HERE/(r+".hepta"),a.LIMIT) for r in ROLE_KEYS}
 facts=selection.capture_file(HERE/"sources.json",65536);v=a.document(facts.raw)
 a.require(a.digest(facts.raw)==META_PIN and v["candidate_sources"]==ROLE_PINS and v["ordinary_profile_changed"] is False and v["actual_G3_owner_qualification"] is False and all(a.digest(s.raw)==ROLE_PINS[r] for r,s in sources.items()),"exact explicit paired source bytes required")
 return sources,facts
def metadata(role,report,report_sha):
 a=current();a.require(role in ROLE_KEYS and report["source_sha256"]==ROLE_PINS[role] and a.check_digest(report_sha),"closed paired role/source")
 abi=report["entry"]
 return {"role":role,"kind":"modular_successor","image_sha256":abi["image_sha256"],"image_bytes":report["child"]["result"]["linked_image_bytes"],"entry_offset":abi["callable_offset"],"source_sha256":report["source_sha256"],"origin_report_sha256":report_sha,"workspace_sha256":report["workspace_sha256"]}
def selection_document(original_value,original_sha,origins,origin_shas):
 a=current()
 a.require(type(original_value) is dict and [r["role"] for r in original_value["owners"]]==["graph","frontend","object","linker"] and set(origins)==set(origin_shas)==set(ROLE_KEYS) and a.check_digest(original_sha),"closed actual four-owner precursor and exactly two replacements")
 return {"schema":SELECTION_SCHEMA,"profile":PROFILE,"current_g3_selection_sha256":original_sha,"pair_source_metadata_sha256":META_PIN,"frontend_report_sha256":origin_shas["frontend"],"object_report_sha256":origin_shas["object"],"owners":[metadata(r["role"],origins[r["role"]],origin_shas[r["role"]]) if r["role"] in ROLE_KEYS else r for r in original_value["owners"]],"cold_qualified":False}
def selection_bytes(original_raw,origins,origin_shas,observer):
 return observer.canonical(selection_document(current().document(original_raw),current().digest(original_raw),origins,origin_shas))
def prepare(context,frontend_folder,frontend_sha,object_folder,object_sha):
 a=current();a.check_context(context)
 folders={"frontend":frontend_folder,"object":object_folder};shas={"frontend":frontend_sha,"object":object_sha}
 a.require(len({Path(x).resolve(strict=True) for x in folders.values()})==2 and all(a.check_digest(s) for s in shas.values()),"distinct exact actual owner origins required")
 sources,facts=current_sources(context.selection)
 files={"current-g3/"+n:r for n,r in context.handoff().items()}
 files.update({name:context.images[name] for name in ("graph.selected.bin","linker.selected.bin")})
 captures=[*sources.values(),facts];origins={}
 for role in ROLE_KEYS:
  folder=Path(folders[role]).resolve(strict=True);image,abi,retained=a.admit_consumer(context,folder,shas[role])
  report=context.selection.capture_file(folder/"report.json",2<<20);request=context.selection.capture_file(folder/"request.json",65536);child=context.selection.capture_file(folder/"native-result.json",2<<20);source=context.selection.capture_file(folder/"input.hepta",a.LIMIT)
  value,wanted=a.document(report.raw),a.document(request.raw)
  a.require(a.digest(report.raw)==shas[role] and source.raw==sources[role].raw and value["source_sha256"]==ROLE_PINS[role] and value["completed_native_calls"]==10 and wanted["parts"]==4 and wanted["namespace"]=="effect_pair_"+role and value["entry"]==abi,"complete current G3 original owner source reproduction required")
  files.update({role+".selected.bin":image,role+"-origin-report.json":report.raw,role+"-origin-request.json":request.raw,role+"-origin-native-result.json":child.raw,role+"-source.hepta":source.raw})
  captures.extend((*retained,report,request,child,source));origins[role]=value
 selected=selection_bytes(context.selected,origins,shas,context.observer);files["selected-owners.json"]=selected;files["pair-source.json"]=facts.raw
 return selected,files,tuple(captures)
def require_source_root(root):
 a=current()
 root=Path(root).resolve(strict=True)
 def git(*args):
  return subprocess.run(["git","-C",str(root),*args],capture_output=True,text=True,check=True,timeout=30).stdout.strip()
 a.require(git("rev-parse","HEAD","HEAD^{tree}").splitlines()==["9a82b6d732ea3458b25f44ca1c5e7a611d092e07","2db532e7d7aeb2adb1ca565801fc9e9afc00a695"] and not git("status","--porcelain=v1"),"exact original clean #1420 source required")
 return root
def binding_fields():return (*current().BINDING_FIELDS,*EXTRA_BINDINGS)
def validate_request(value,root):
 a=current();root=require_source_root(root);keys={"schema","source_root","driver_root","current_driver_root","entry","namespace","parts","budgets",*binding_fields()}
 a.require(type(value) is dict and set(value)==keys and value["schema"]==REQUEST_SCHEMA and value["source_root"]==str(root) and value["driver_root"]==str(HERE) and value["current_driver_root"]==str(a.HERE) and value["entry"]=="f0" and value["budgets"]==a.BUDGETS and type(value["parts"]) is int and 2<=value["parts"]<=64 and type(value["namespace"]) is str and re.fullmatch("[a-z][a-z0-9_]{0,47}",value["namespace"]) is not None and all(a.check_digest(value[key]) for key in binding_fields()) and value["pair_source_metadata_sha256"]==META_PIN and value["frontend_report_sha256"]!=value["object_report_sha256"],"closed paired request and original owner budgets required")
def validate_child(observed,request,request_raw):
 a=current();a.require(type(observed) is dict and observed["schema"]==CHILD_SCHEMA and observed["status"]==STATUS and observed["error"] is None and observed["request_sha256"]==a.digest(request_raw) and all(observed[key]==request[key] for key in binding_fields()) and observed["retained_inputs_unchanged"] is True and observed["target_image_loaded"] is False and observed["target_image_executed"] is False and type(observed["completed_native_calls"]) is int and observed["completed_native_calls"]==len(observed["observations"])==2*request["parts"]+2,"paired complete child count and provenance")
def read_selection(folder,request,observer,selection,chain):
 a=current();captures=[]
 def take(name,limit=8<<20):
  x=selection.capture_file(folder/name,limit);captures.append(x);return x
 base=folder/"current-g3";corpus,corpus_files=chain.read_corpus(base,request["corpus_sha256"],observer,selection)
 a.require(corpus["baseline_selection_sha256"]==request["baseline_selection_sha256"] and corpus["baseline_chain_report_sha256"]==request["baseline_chain_report_sha256"],"original baseline differs")
 original_images,original_files=chain.selected_images(base,request["current_g3_selection_sha256"],3,corpus,observer,selection)
 original_value=take("current-g3/selected-owners.json",65536);sources,facts=current_sources(selection)
 a.require(take("pair-source.json",65536).raw==facts.raw and a.digest(facts.raw)==request["pair_source_metadata_sha256"],"explicit paired source pin differs")
 origins={};shas={}
 for role in ROLE_KEYS:
  source=sources[role];a.require(take(role+"-source.hepta",a.LIMIT).raw==source.raw,"exact role source differs")
  origin=take(role+"-origin-report.json",2<<20);origin_request=take(role+"-origin-request.json",65536);origin_child=take(role+"-origin-native-result.json",2<<20)
  report,wanted,observed=a.document(origin.raw),a.document(origin_request.raw),a.document(origin_child.raw)
  a.validate_request(wanted,Path(request["source_root"]));a.validate_child(observed,wanted,origin_request.raw,observer)
  expected=request[role+"_report_sha256"]
  a.require(a.digest(origin.raw)==expected and report["schema"]==a.REPORT_SCHEMA and report["status"]==a.STATUS and report["child"]==observed and report["request_sha256"]==a.digest(origin_request.raw) and report["native_report_sha256"]==a.digest(origin_child.raw) and report["source_sha256"]==wanted["source_sha256"]==ROLE_PINS[role] and report["selection_sha256"]==wanted["selection_sha256"]==request["current_g3_selection_sha256"] and all(report[key]==wanted[key]==request[key] for key in ("source_map_sha256","driver_source_map_sha256","corpus_sha256","baseline_selection_sha256","baseline_chain_report_sha256","generations_report_sha256")) and report["budgets_per_owned_process"]==a.BUDGETS and observer.owner_completed(report["owner"]) and wanted["parts"]==4 and wanted["namespace"]=="effect_pair_"+role and report["completed_native_calls"]==10 and report["target_image_loaded"] is False and report["target_image_executed"] is False,"paired complete current G3 origin differs")
  origins[role]=report;shas[role]=expected
 selected=take("selected-owners.json",65536);expected=selection_bytes(original_value.raw,origins,shas,observer)
 a.require(selected.raw==expected and a.digest(expected)==request["selection_sha256"],"only two actual complete paired owners may be selected")
 old={r["role"]:raw for r,raw in original_images};images=[]
 for row in a.document(selected.raw)["owners"]:
  item=take(row["role"]+".selected.bin")
  a.require(type(row["image_bytes"]) is int and len(item.raw)==row["image_bytes"] and a.digest(item.raw)==row["image_sha256"] and row["kind"]=="modular_successor" and type(row["entry_offset"]) is int and 256<=row["entry_offset"]<=len(item.raw)-13,"exact admitted slot owner image")
  if row["role"] not in ROLE_KEYS:a.require(item.raw==old[row["role"]],"original G3 graph/linker changed")
  images.append((row,item.raw))
 return images,(*captures,*sources.values(),facts,*corpus_files,*original_files)
def reconcile(folder,observed,selected,workspace,context):
 return original().reconcile(folder,observed,selected,workspace,context)
def context_bindings(request,context,selected,word64_pins,pair_facts):
 a=current()
 actual={"source_map_sha256":a.digest(context.pins),"driver_source_map_sha256":a.digest(context.driver_pins),"word64_driver_source_map_sha256":a.digest(word64_pins),"corpus_sha256":a.digest(context.corpus),"selection_sha256":a.digest(selected),"current_g3_selection_sha256":a.digest(context.selected),"baseline_selection_sha256":a.digest(context.images["baseline-selected-owners.json"]),"baseline_chain_report_sha256":context.baseline_sha,"generations_report_sha256":context.generations_sha,"pair_source_metadata_sha256":a.digest(pair_facts)}
 a.require(all(request[k]==v for k,v in actual.items()),"paired current source and actual lineage bindings")

def admit_consumer(context, folder, expected_sha):
    """Re-admit actual complete v8/v9 compilation without loading the target."""
    a = current()
    a.check_context(context)
    a.require(a.check_digest(expected_sha), "explicit word64 consumer report digest required")
    folder = Path(folder).resolve(strict=True)
    observer, selection = context.observer, context.selection
    captures = [a.EvidenceTree(folder, selection)]
    def take(name, limit=8 << 20):
        value = selection.capture_file(folder / name, limit)
        captures.append(value)
        return value
    report_file = take("report.json", 2 << 20)
    a.require(a.digest(report_file.raw) == expected_sha, "selected word64 consumer report differs")
    report = a.document(report_file.raw)
    request_file, child_file = take("request.json", 65536), take("native-result.json", 2 << 20)
    wanted, observed = a.document(request_file.raw), a.document(child_file.raw)
    validate_request(wanted, context.root)
    validate_child(observed, wanted, request_file.raw)
    a.require(report["schema"] == REPORT_SCHEMA and report["status"] == STATUS
        and report["source_root"] == str(context.root) and report["driver_root"] == str(HERE)
        and report["child"] == observed and report["request_sha256"] == a.digest(request_file.raw)
        and report["native_report_sha256"] == a.digest(child_file.raw)
        and all(report[key] == wanted[key] for key in binding_fields())
        and report["baseline_chain_report_sha256"] == context.baseline_sha
        and report["generations_report_sha256"] == context.generations_sha
        and report["budgets_per_owned_process"] == a.BUDGETS
        and report["target_image_loaded"] is False and report["target_image_executed"] is False
        and report["classic_six_argument_entry_provided"] is False
        and report["whole_product_native_complete"] is False and report["ordinary_compiler_profile_changed"] is False
        and report["completed_native_calls"] == observed["completed_native_calls"],
        "word64 consumer actual original report differs")
    tail = [str(HERE / "run_pair_consumer.py"), "--compiler-root", str(context.root),
        "--child", str(folder / "request.json"), "--request-sha256", a.digest(request_file.raw)]
    captures.extend(a.bind_owner(folder, report["owner"], observer, selection, command_tail=tail))
    selected, expected_files, origin_captures = prepare(context, report["frontend_folder"], wanted["frontend_report_sha256"], report["object_folder"], wanted["object_report_sha256"])
    captures.extend(origin_captures)
    pins, driver_captures = snapshot(selection, observer)
    captures.extend(driver_captures)
    context_bindings(wanted, context, selected, pins, expected_files["pair-source.json"])
    expected_files["word64-source-map.json"] = pins
    for name, raw in expected_files.items():
        a.require(take(name, observer.MAX_PIN_BYTES if name.endswith("source-map.json") else 8 << 20).raw == raw,
                  "word64 original parent handoff differs: " + name)
    source, workspace, facts = take("input.hepta", a.LIMIT), take("workspace.json"), take("partition.json", 2 << 20)
    a.require(a.digest(source.raw) == wanted["source_sha256"]
        and a.digest(workspace.raw) == wanted["workspace_sha256"]
        and a.digest(facts.raw) == wanted["partition_sha256"]
        and a.digest(pins) == wanted["word64_driver_source_map_sha256"], "word64 retained source identity differs")
    binding = sibling("word64_partition_binding")
    a.require((workspace.raw, facts.raw) == binding.partition(source.raw, wanted["namespace"], wanted["parts"]),
              "complete original v8/v9 source no longer derives its retained partition")
    binding.bind_partition(workspace.raw, facts.raw, wanted["namespace"], wanted["parts"])
    mutable, products = reconcile(folder, observed, selected, workspace.raw, context)
    a.require(report["mutable_files_reconciled"] == mutable
        and report["native_products_bound_to_actual_outputs"] == products,
        "word64 original output reconciliation differs")
    image, linked, descriptor = take("compiled.elf", a.LIMIT), take("compiled.linked"), take("compiled.abi", 65536)
    abi = observed["result"]["entry"]
    a.require(abi == report["entry"] and abi["image_sha256"] == a.digest(image.raw)
        and abi["payload_sha256"] == a.digest(linked.raw) and abi["descriptor_sha256"] == a.digest(descriptor.raw)
        and report["linked_image_sha256"] == a.digest(image.raw)
        and report["linked_payload_sha256"] == a.digest(linked.raw)
        and abi["parameters"] == ["readbuf", "mutbuf", "mutbuf"] and abi["returns"] == ["u32"]
        and abi["effects"] == ["read", "write", "trap"] and 256 <= len(image.raw) < a.LIMIT
        and type(abi["callable_offset"]) is int and 256 <= abi["callable_offset"] <= len(image.raw) - 13,
        "word64 actual complete image, payload and slot ABI differ")
    for capture in captures:
        capture.recheck()
    context.recheck()
    return image.raw, abi, (context, *captures)


