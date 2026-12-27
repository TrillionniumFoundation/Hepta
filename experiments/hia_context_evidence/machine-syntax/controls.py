"""Mutation checks use only fixed declarative inputs and a previously matched MCP receipt."""
from copy import deepcopy
import json, runpy, sys
from pathlib import Path
from types import SimpleNamespace

here=Path(__file__).resolve().parent
s=SimpleNamespace(**{k:v for k,v in runpy.run_path(str(here/"contract.py")).items() if k[:1]!="_"})
src=(here.parent/"agent-contract/weighted.hepta").read_bytes()
report=json.loads((here.parent/"agent-machine/controls.json").read_bytes())["controls"]
args=report["profile"]["example"]["arguments"]
good=report["short"]
raw=(here/"weighted.hiaplan").read_bytes()
assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
assert raw==s.render(args,good,14)
assert s.parse(raw,src)[0]==args
assert s.check(raw,src,good)==json.loads((here/"weighted.json").read_bytes())["verified"]
seen={}
def reject(tag,expected,f):
    try:
        f()
    except s.Diagnostic as e:
        assert e.info["code"]==expected and tag not in seen,(tag,e.info)
        seen[tag]=e.info
        return
    raise AssertionError(tag)
for tag,old,new,code in (
    ("version","hia-plan.v1","hia-plan.v2","E_DECLARATION"),
    ("target","sysv-amd64","win64","E_DECLARATION"),
    ("cpu","baseline","avx512","E_DECLARATION"),
    ("abi","valid-sysv-call","any","E_DECLARATION"),
    ("post","same-u64-return-as-core","any","E_DECLARATION"),
    ("effects","no-body-memory","all","E_DECLARATION"),
    ("alignment","align 16","align 8","E_DECLARATION"),
    ("budget","bytes 14","bytes 13","E_BUDGET"),
    ("ceiling","bytes 14","bytes 645","E_RANGE"),
    ("noncanonical","bytes 14","bytes 014","E_RANGE"),
    ("target_register","rdi keep","rsp keep","E_TARGET"),
    ("form","reg rdi","imm64 rdi","E_FORM"),
    ("constant_destination","reg rdi","literal rdi","E_TARGET"),
    ("return","return rax","return r14","E_RETURN"),
    ("offset","at 10","at 11","E_OFFSET"),
    ("instruction","imul op0","sub op0","E_INSTRUCTION"),
    ("origin","sub op2","sub op1","E_INSTRUCTION"),
    ("position","sub op2","sub op3","E_RANGE"),
    ("role","sub op2","load op2","E_ROLE"),
    ("implicit_return","at 13 1 ret term\n","","E_LAYOUT"),
    ("order","rdi keep","rdi auto","E_OPERAND_ORDER"),
    ("duplicate","step total","step product","E_DEFINITION"),
    ("rebind","return rax","return rdi","E_PLAN_BINDING"),
    ("core",good["core_sha256"],"0"*64,"E_CORE_BINDING"),
    ("trailer","end\n","end\ncommit\n","E_TRAILING")):
    assert raw.count(old.encode())
    reject(tag,code,lambda:s.check(raw.replace(old.encode(),new.encode(),1),src,good))
for tag,blob in (("empty",b""),("utf8",raw+b"\xff\n"),("no_lf",raw[:-1]),("size",raw*100)):
    reject(tag,"E_TEXT",lambda:s.check(blob,src,good))
reject("stale_source","E_DECLARATION",lambda:s.check(raw,src+b"\n",good))
for key,value,code in (("executed",True,"E_SCOPE"),("text_bytes",13,"E_COVERAGE"),
                      ("differential_text_equal",False,"E_POSTCONDITION"),("object_format","PE","E_RESULT")):
    reject(key,code,lambda:s.check(raw,src,{**good,key:value}))
for key,code in (("expression_equal","E_POSTCONDITION"),("decoded_boundaries_equal","E_POSTCONDITION"),
                 ("assumed_call_and_return","E_POSTCONDITION"),("no_body_memory_operands","E_EFFECT")):
    item=deepcopy(good)
    item["identity"][key]=False
    reject(key,code,lambda:s.check(raw,src,item))
item=deepcopy(good)
item["locations"][1]["file"][0]+=1
reject("file_position","E_FILE_MAP",lambda:s.check(raw,src,item))
print(json.dumps(dict(negative=len(seen),diagnostics=seen),sort_keys=True,indent=2))
