from pathlib import Path
from hashlib import sha1, sha256
import ast
import base64
import json
import zlib

ROOT=Path(__file__).resolve().parent
cfg=json.loads((ROOT/"INPUTS.json").read_bytes())

def pin(raw):
    return dict(bytes=len(raw),sha256=sha256(raw).hexdigest(),
                git_blob=sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest())

def pair(p):
    return (p["bytes"],p["sha256"])

bound=cfg["bound"]["content"]; unbound=cfg["unbound"]["content"]
assert pin(bound.encode())["git_blob"]==cfg["bound"]["git_blob"]
assert pin(unbound.encode())["git_blob"]==cfg["unbound"]["git_blob"]
assert cfg["actual_readback_raw"]==json.dumps(cfg["actual_readback"],sort_keys=True,indent=2)+"\n"
actual=cfg["actual_readback"]["selector_binding_inputs"]
bindings={}
names={}
tree=ast.parse(bound)
wanted=("REPORT_EXPANDED","CALLS_EXPANDED","OBSERVED_HEAD","OBSERVED_TREE",
        "OBSERVED_SOURCE_MAP","OBSERVED_SOURCE_FILES","OBSERVED_SOURCE_MAP_BYTES",
        "OBSERVED_CAPTURE_COUNT")
for n in tree.body:
    if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
        name=n.targets[0].id
        if name in wanted or name in ("OBSERVED_SOURCE_BASE","OBSERVED_ROOT_RECEIPT"):
            bindings[name]=ast.literal_eval(n.value)
        if name in ("PINS",*wanted):
            names[name]=n
pins=names["PINS"].value
assert isinstance(pins,ast.Dict)
for k,v in zip(pins.keys,pins.values):
    if isinstance(k,ast.Name) and k.id in ("RANK","REPORT","CALLS","OBSERVER"):
        bindings[k.id]=ast.literal_eval(v)
data={}
for item in cfg["data"]:
    raw=base64.b64decode(item["base64"],validate=True)
    assert pin(raw)=={k:item[k] for k in ("bytes","sha256","git_blob")}
    assert pair(item)==bindings[item["name"]]
    data[item["name"]]=dict(raw=raw,pin=pin(raw))
for name,actual_key in (("REPORT","report_expanded"),("CALLS","calls_expanded")):
    decoder=zlib.decompressobj(31)
    raw=decoder.decompress(data[name]["raw"])+decoder.flush()
    assert decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
    assert pair(pin(raw))==pair(actual[actual_key])==bindings[name+"_EXPANDED"]
    data[name]["expanded_pin"]=pin(raw)
assert pair(data["RANK"]["pin"])==pair(actual["rank"])
constructor=cfg["constructor"]
constructor_pin=pin(constructor["content"].encode())
assert constructor_pin["git_blob"]==constructor["git_blob"]
assert pair(constructor_pin)==bindings["OBSERVER"]
expected={
 "REPORT_EXPANDED":pair(actual["report_expanded"]),
 "CALLS_EXPANDED":pair(actual["calls_expanded"]),
 "OBSERVED_HEAD":actual["source_head"],
 "OBSERVED_TREE":actual["source_tree"],
 "OBSERVED_SOURCE_MAP":actual["source_map"]["sha256"],
 "OBSERVED_SOURCE_FILES":actual["source_files"],
 "OBSERVED_SOURCE_MAP_BYTES":actual["source_map"]["bytes"],
 "OBSERVED_CAPTURE_COUNT":actual["captured_inputs"],
 "OBSERVED_SOURCE_BASE":actual["source_base"],
 "OBSERVED_ROOT_RECEIPT":pair(actual["root_receipt"]),
}
assert all(bindings[k]==v for k,v in expected.items())
offsets=[0]
for line in bound.splitlines(keepends=True): offsets.append(offsets[-1]+len(line))
def span(n):
    return offsets[n.lineno-1]+n.col_offset,offsets[n.end_lineno-1]+n.end_col_offset
edits=[]
for key in wanted: edits.append((*span(names[key].value),"None"))
for k,v in zip(pins.keys,pins.values):
    if isinstance(k,ast.Name) and k.id in ("RANK","REPORT","CALLS","OBSERVER"):
        edits.append((*span(v),"None"))
assert len(edits)==12
restored=bound
for start,end,value in sorted(edits,reverse=True): restored=restored[:start]+value+restored[end:]
assert restored==unbound
def defs(text):
    return {n.name:ast.get_source_segment(text,n) for n in ast.parse(text).body
            if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
before_defs=defs(unbound); after_defs=defs(bound)
assert before_defs==after_defs
report=dict(schema="hepta.audit.current-base-selector-independent-binding-peer.v1",
 status="STATIC_PEER_GO_ACTUAL_12_BINDINGS",
 source_candidate=cfg["candidate"],bound_selector=pin(bound.encode()),
 unbound_selector=pin(unbound.encode()),whole_twelve_slot_inverse_exact=True,
 complete_function_and_class_bodies_identical=list(before_defs),
 actual_raw_readback=pin(cfg["actual_readback_raw"].encode()),
 actual_construction_source_head=actual["source_head"],
 actual_construction_source_tree=actual["source_tree"],
 actual_construction_run=cfg["actual_readback"]["run_id"],
 actual_construction_job=cfg["actual_readback"]["job_id"],
 actual_source_map=actual["source_map"],actual_source_files=actual["source_files"],
 actual_capture_count=actual["captured_inputs"],
 observed_bindings=bindings,constructor=constructor_pin,
 data={n:{k:v for k,v in row.items() if k!="raw"} for n,row in data.items()},
 compressed_streams_complete_no_extra_members_or_trailing_bytes=True,
 current_authority_count=1914,
 project_imported=False,native_executed=False,new_project_calls=0,
 prior_qualification_transferred=False,
 scope="Full static inverse and actual original data bindings; no source gate or normal preparation qualification.")
raw=(json.dumps(report,sort_keys=True,indent=2)+"\n").encode()
(ROOT/"PEER.json").write_bytes(raw)
print(json.dumps(dict(status=report["status"],peer=pin(raw),
                     unchanged_bodies=len(before_defs),output=str(ROOT/"PEER.json"))))
