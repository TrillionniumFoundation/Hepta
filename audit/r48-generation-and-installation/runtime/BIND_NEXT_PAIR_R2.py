#!/usr/bin/env python3
"""Render the two original generation recipe leaves after actual Core publication."""
import argparse, ast, hashlib, json, re
from pathlib import Path

BASE = "333180a933d27aff3261af1c8c10adb3c6786385"
OLD_CORE = "bd9bf30047abc05bb349a21d9fe914924d36a95f"
BRANCH = "codex/hia-runtime-core-main-d5d9-a79e-r1"
FACTORY = ".github/scripts/hia_cloud_source_pair.py"
WORKFLOW = ".github/workflows/hia-cloud-source-pair.yml"

def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}

def render(packet, binding):
    assert packet["ready"] is False and packet["runtime_base"] == BASE
    assert packet["branch"] == BRANCH
    assert set(binding) == {"published_core_commit","published_core_tree"}
    commit, tree = binding["published_core_commit"], binding["published_core_tree"]
    assert type(commit) is str and re.fullmatch("[0-9a-f]{40}",commit) and commit != OLD_CORE
    assert type(tree) is str and re.fullmatch("[0-9a-f]{40}",tree)
    before = {}
    for name in (FACTORY,WORKFLOW):
        record=packet["before"][name]
        raw=record["original_content_text"].encode()
        assert pin(raw)=={k:record[k] for k in ("bytes","sha256","git_blob")}
        before[name]=raw
    factory_spans=[
        ('BRANCH = "codex/hia-runtime-frozen-main-pair-a79e-r1"\n', 'BRANCH = "'+BRANCH+'"\n'),
        ("BASE = '775fe613f04bc41fe3371b70491508762ef4993c'\n","BASE = "+repr(BASE)+"\n"),
        ("SEED_PARENT = '775fe613f04bc41fe3371b70491508762ef4993c'\n","SEED_PARENT = "+repr(BASE)+"\n"),
        ("CORE = 'bd9bf30047abc05bb349a21d9fe914924d36a95f'\n","CORE = "+repr(commit)+"\n"),
        ("CORE_TREE = 'ceb73f92ab08f97523ef63a63a79d983428d43f3'\n","CORE_TREE = "+repr(tree)+"\n"),
        ("OLD_CORE = '69ba20ce81f3145cccdcd785db3cbc18cae9a64c'\n","OLD_CORE = "+repr(OLD_CORE)+"\n"),
        ("ARM_QUALIFICATION_PIN = {'bytes': 84840, 'sha256': '0d33893245fa83a3545f229358a9fcababdc9896b53821746c9b07ccd4ba8d36'}\n",
         "ARM_QUALIFICATION_PIN = {'bytes': 84840, 'sha256': '20a3c9adc2487154520234b2e56812bae953e1e785784661971f7c305969b36a'}\n"),
        ("ARM_EXPORTER_PIN = {'bytes': 116760, 'sha256': 'e930659fd2b76c7bd1384a0aa17c619f223c620bebc191ecbee3b17202e82ffd'}\n",
         "ARM_EXPORTER_PIN = {'bytes': 116808, 'sha256': '73614509bfebd531e8926511f335398820f442e3f33c1e3d0ef60650c83a714a'}\n")]
    workflow_spans=[
        ("    branches: ['integration/hia-runtime-core648-source-pair-a79e-r1', 'integration/hia-runtime-unified-core-source-pair-a79e-r1', 'codex/hia-runtime-frozen-main-pair-a79e-r1']\n", "    branches: ['integration/hia-runtime-core648-source-pair-a79e-r1', 'integration/hia-runtime-unified-core-source-pair-a79e-r1', 'codex/hia-runtime-frozen-main-pair-a79e-r1', 'codex/hia-runtime-core-main-d5d9-a79e-r1']\n"),
        ("          ref: "+OLD_CORE+"\n","          ref: "+commit+"\n"),
        ('          expected="'+OLD_CORE+'"\n','          expected="'+commit+'"\n'),
        ('          assert release["core"]["tree"]=="ceb73f92ab08f97523ef63a63a79d983428d43f3"\n',
         '          assert release["core"]["tree"]=="'+tree+'"\n')]
    results={}
    for name,spans in ((FACTORY,factory_spans),(WORKFLOW,workflow_spans)):
        current=before[name];records=[]
        for old,new in spans:
            a,b=old.encode(),new.encode()
            assert current.count(a)==1 and a!=b
            old_pin=pin(current); current=current.replace(a,b,1)
            records.append({"before":old,"after":new,"before_full":old_pin,"after_full":pin(current)})
        inverse=current
        for old,new in reversed(spans):
            a,b=old.encode(),new.encode()
            assert inverse.count(b)==1
            inverse=inverse.replace(b,a,1)
        assert inverse==before[name]
        if name==FACTORY:
            kinds=(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)
            a=[ast.dump(x,include_attributes=False) for x in ast.parse(before[name]).body if isinstance(x,kinds)]
            b=[ast.dump(x,include_attributes=False) for x in ast.parse(current).body if isinstance(x,kinds)]
            assert len(a)==27 and a==b
        results[name]={"before":pin(before[name]),"after":pin(current),"spans":records,"after_content_text":current.decode()}
    return {"schema":"hepta.audit.runtime333-next-pair-bound-seed-review.v2",
            "status":"SOURCE_CANDIDATE_ONLY","runtime_base":BASE,"seed_sole_parent":BASE,
            "core_commit":commit,"core_tree":tree,"old_core":OLD_CORE,"branch":BRANCH,
            "generation_seconds":[180,180,180],"cleanup_seconds":3,"whole_seconds":570,
            "actual_product_executions":0,"generation_executions":0,"ref_writes":0,
            "expected_output_domain_count":36,"final_runtime_commit":None,"leaves":results}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--packet",required=True)
    parser.add_argument("--binding",required=True)
    parser.add_argument("--output",required=True)
    args=parser.parse_args()
    result=render(json.loads(Path(args.packet).read_bytes()),json.loads(Path(args.binding).read_bytes()))
    destination=Path(args.output)
    raw=(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with destination.open("xb") as out: out.write(raw)
    assert destination.read_bytes()==raw
    print(json.dumps({"output":str(destination),**pin(raw)},sort_keys=True))
if __name__=="__main__":
    main()
