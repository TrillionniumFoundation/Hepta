"""Construct exact named preimages from fixed public sources, without product execution."""
from __future__ import annotations
import ast, base64, concurrent.futures, hashlib, json, time, urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def canonical(v): return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def pin(b): return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def git(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def load_original_replay():
    path=ROOT/"inputs/exact-binding.py";raw=path.read_bytes()
    assert git(raw)=="9ca4b507d01403229aabb2fde2e5b704e6965073" and len(raw)==55415
    names={"BindingRefused","require","pin","_keys","replay_relation"}
    chosen=[n for n in ast.parse(raw).body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in names]
    assert len(chosen)==5
    ns={"base64":base64,"sha256":hashlib.sha256}
    exec(compile(ast.Module(body=chosen,type_ignores=[]),str(path),"exec",dont_inherit=True),ns)
    return ns["replay_relation"],pin(raw)
def fetch(commit,name,row,candidates):
    for p in candidates:
        if p.is_file():
            data=p.read_bytes()
            if len(data)==row["bytes"] and git(data)==row["git"]: return data
    with urllib.request.urlopen("https://raw.githubusercontent.com/TrillionniumFoundation/Hepta/"+commit+"/"+name,timeout=15) as stream:
        data=stream.read(row["bytes"]+1)
    assert len(data)==row["bytes"] and git(data)==row["git"],name
    return data
def relation(before,after):
    left=0
    while left<min(len(before),len(after)) and before[left]==after[left]: left+=1
    tail=0
    while tail<min(len(before)-left,len(after)-left) and before[-1-tail]==after[-1-tail]: tail+=1
    end_before=len(before)-tail if tail else len(before);end_after=len(after)-tail if tail else len(after)
    if left==end_before:
        assert left
        left-=1
    old,new=before[left:end_before],after[left:end_after]
    assert old and old!=new
    return {"before":pin(before),"after":pin(after),"before_base64":base64.b64encode(before).decode(),
        "edits":[{"offset":left,"old_base64":base64.b64encode(old).decode(),"new_base64":base64.b64encode(new).decode()}]}
def main():
    started=time.monotonic()
    input_raw=(ROOT/"CONSTRUCTOR_INPUTS_V2.json").read_bytes();inputs=json.loads(input_raw)
    assert inputs["old_commit"]=="81635e24f56c18120f7430bece161452324a6718"
    assert inputs["old_tree"]=="d882544cdfd624fa88a1f675dacbc87bc5276cea"
    assert inputs["current_commit"]=="a489430287afa021f20772adaffb407267bd8cd0"
    out=ROOT/"constructor-data";out.mkdir(exist_ok=False)
    def pair(row):
        name=row["path"]
        current=fetch(inputs["current_commit"],name,row["current"],[ROOT/"closure-current"/name])
        before=fetch(inputs["old_commit"],name,row["retained"],[ROOT/"closure-history"/name,ROOT/"closure-current"/name])
        for side,data in (("before",before),("current",current)):
            p=out/side/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
        if row["closed_old_endpoint"] is not None: assert pin(before)==row["closed_old_endpoint"],name
        return name,(before,current)
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex: pairs=dict(ex.map(pair,inputs["rows"]))
    replay,binding_pin=load_original_replay()
    data=json.loads((ROOT/"RELATIONS.json").read_bytes())
    selected=dict(data["relations"]);observations=[]
    for row in inputs["rows"]:
        name=row["path"];before,current=pairs[name]
        if before!=current:
            chosen=relation(before,current)
            assert replay(before,chosen)==current
            if name in selected: assert selected[name]==chosen
            selected[name]=chosen
        observations.append({"path":name,"retained":dict(pin(before),git=git(before)),
            "actual":dict(pin(current),git=git(current)),"changed":before!=current,
            "closed_old_endpoint_matched":row["closed_old_endpoint"] is not None,
            "complete_replay_verified":before!=current})
    # The two consumers must agree on exactly the same named old buffer.
    history=json.loads((ROOT/"source-history.json").read_bytes())
    overlaps=[]
    for name in history["relations"]:
        if name in pairs:
            old,now=pairs[name]
            assert pin(old)==history["relations"][name]["after"],name
            assert old==(ROOT/"closure-history"/name).read_bytes(),name
            overlaps.append(name)
    assert set(overlaps)=={"docs/HIA_SELFHOST_CORE_SUPPORT.json","hepta/hia_core_admission_sources.py","tools/hia_selfhost_contract.py"}
    table=pairs["examples/hia_bootstrap/release_stage_sources.tsv"][1]
    lines=table.splitlines(keepends=True)
    assert lines[0]==b"stage\t37\t153\n"
    stage36=b"stage\t36\t152\n"+b"".join(line for line in lines[1:] if line.split(b"\t")[1]!=b"37")
    source_profile=json.loads((ROOT/"closure-current/docs/HIA_CURRENT_CONSTRUCTOR_CONSUMERS_SOURCE_V1.json").read_bytes())
    assert pin(stage36)==source_profile["relations"]["examples/hia_bootstrap/release_stage_sources.tsv"]["after"]
    root_graph=pairs["examples/hia_bootstrap/release_stage_generation_root.hiastd"][1]
    assert pin(root_graph)=={"bytes":107716,"sha256":"5afcbcc3ebb247501cb2fd6aef14b59a96396bb6f5d1b58a96775ed7ad6ecefc"}
    for name,(before,current) in pairs.items():
        assert (out/"before"/name).read_bytes()==before and (out/"current"/name).read_bytes()==current
    assert (ROOT/"CONSTRUCTOR_INPUTS_V2.json").read_bytes()==input_raw
    packet={"schema":"hepta.hia.current1913-source-preimage-seed-data.v1",
        "current_commit":inputs["current_commit"],"current_tree":inputs["current_tree"],
        "constructor_predecessor_commit":inputs["old_commit"],"constructor_predecessor_tree":inputs["old_tree"],
        "relations":selected,"views":{"constructor_table_stage36":pin(stage36),"root_graph":pin(root_graph)},
        "registry_activated":False,"native_execution_performed":False,"supplier_bound":False,
        "historical_qualification_transferred":False}
    packet_raw=canonical(packet);(ROOT/"SOURCE-PREIMAGES.json").write_bytes(packet_raw)
    result={"schema":"hepta.hia.current1913-constructor-source-data-readback.v1","passed":True,
        "scope":"COMPLETE_SOURCE_DATA_REPLAY_ONLY","seconds":time.monotonic()-started,
        "old_commit":inputs["old_commit"],"old_tree":inputs["old_tree"],
        "current_commit":inputs["current_commit"],"current_tree":inputs["current_tree"],
        "full_current_and_retained_pairs":len(pairs),"pair_bytes":sum(len(a)+len(b) for a,b in pairs.values()),
        "changed_pair_count":sum(r["changed"] for r in observations),"observations":observations,
        "historical_consumer_same_buffer_constraints":overlaps,"source_relation_count":len(selected),
        "original_binding_replay_source":binding_pin,"source_packet":dict(pin(packet_raw),git=git(packet_raw)),
        "views":packet["views"],"all_input_bytes_unchanged":True,"registry_activated":False,
        "native_execution_performed":False,"compiler_or_product_identity_qualified":False,
        "historical_qualification_transferred":False,"source_inputs_are_current":True}
    (ROOT/"CONSTRUCTOR-DATA-RESULT.json").write_bytes(canonical(result))
    print(json.dumps({k:result[k] for k in ("passed","seconds","full_current_and_retained_pairs","changed_pair_count","historical_consumer_same_buffer_constraints","source_relation_count","source_packet")},sort_keys=True))
if __name__=="__main__":
    try:main()
    except BaseException as error:
        (ROOT/"CONSTRUCTOR-DATA-FAIL.json").write_bytes(canonical({"passed":False,"error_type":type(error).__name__,"error":str(error),"native_execution_performed":False}))
        raise
