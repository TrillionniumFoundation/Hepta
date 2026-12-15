"""Extract fixed complete adapter program descriptors; no product imports or execution."""
import ast,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def git(raw):return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
sources={
"tools.hia_native_final_proof_consumer_prepare":(61612,"3db260e4c881c16d07ff474316f3b8154078ff17","prepare"),
"tools.verify_hia_current_constructor_components":(10103,"941ac31a70fedcc0caa1f7c211f250805cf7a585","run"),
"tools.hia_current_composition_ordinary_views":(30149,"b5b8a1a930dbab8a1abfc9d7fe74d4d8edfc0e64","selected_namespace")}
originals={};prepared={};actual={}
for module,(size,expected,entry)in sources.items():
 path=module.replace(".","/")+".py";raw=(ROOT/"inputs"/path).read_bytes()
 assert len(raw)==size and git(raw)==expected
 originals[path]=raw
 parsed=ast.parse(raw);selected=[n for n in parsed.body if isinstance(n,ast.FunctionDef)and n.name==entry]
 assert len(selected)==1
 body=ast.get_source_segment(raw.decode(),selected[0]).encode()
 prepared[module]={"module":module,"entry":entry,"source":pin(raw),"program_sha256":hashlib.sha256(body).hexdigest()}
 actual[path]={"source":pin(raw),"git_blob":git(raw),"function":entry,"complete_function":pin(body)}
factory=prepared["tools.hia_current_composition_ordinary_views"]
operations={"ordinary":("tools.hia_native_final_proof_consumer_prepare",("publication_policy_reader","_publication_policy_view")),
"component":("tools.verify_hia_current_constructor_components",("binding","constructor","component_constructor"))}
adapters={}
for operation,(module,exports)in operations.items():
 adapters[operation]={**prepared[module],"factory":factory,
 "namespace":{name:{"kind":"function"if operation=="ordinary"else"namespace","factory_export":name}for name in exports}}
for path,raw in originals.items():assert(ROOT/"inputs"/path).read_bytes()==raw
result={"schema":"hepta.audit.current1913-fixed-adapter-data.v1",
"source_commit":"9029e1172bee41697bb856a20b7b763e3b18bd82",
"source_tree":"b0e9e921387c6ee612286a8bc518955ce2d656e0",
"adapters":adapters,"actual_complete_sources":actual,"input_bytes_unchanged":True,
"product_module_imported":False,"adapter_executed":False,"registry_activated":False,
"complete_supplier_or_physical_inputs_present":False,
"scope":"Actual complete source/function descriptor extraction only; host capture closure and actual supplier admission remain required."}
raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
(ROOT/"ADAPTER_DATA.json").write_bytes(raw)
print(json.dumps({"passed":True,"data":pin(raw),"git_blob":git(raw),"adapters":adapters},sort_keys=True))
