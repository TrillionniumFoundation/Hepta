"""Combined CFG/call proof subjects using exact original pure bodies."""
import importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from tools.qualify_hia_program import function,block,branch,jump,constant,operation,ret
from tests.test_hia_program_native import scalar_document
OLD=HERE.parent/"hia_arm64_authored_calls_cfg_20261224"
s=importlib.util.spec_from_file_location("calls_profile_exact",OLD/"profile.py");m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
admit=m.admit
def fixtures():
    edge=next(f for f in scalar_document()["functions"] if f["name"]=="edge_swap")
    original=assemble_program((ROOT/"tests/fixtures/hia_arm64_call_module/calls.hepta").read_bytes()).as_dict()
    bodies={f["name"]:f for f in original["functions"]}
    params=[("a","u64"),("b","u64"),("n","u64")]
    wrap=function("hia_call_loop",params,["u64"],[],[
        block("entry",params,[operation("call",["a","b","n"],[("r","u64")],function="edge_swap"),
              constant("k","u64",19),operation("int.add.wrap",["r","k"],[("result","u64")])],ret("result"))])
    a={"schema":"hepta.hia.program.v8","module":"hia_combined_loop_call","functions":[wrap,edge],"exports":["hia_call_loop"]}
    params=[("a","u64"),("b","u64")]
    wrap=function("hia_branch_nested",params,["u64"],[],[
        block("entry",params,[operation("compare.lt",["a","b"],[("c","bool")])],branch("c","small",["a","b"],"large",["a","b"])),
        block("small",[("sa","u64"),("sb","u64")],[operation("call",["sa","sb"],[("r0","u64")],function="alpha")],jump("done","r0")),
        block("large",[("la","u64"),("lb","u64")],[operation("call",["lb","la"],[("r1","u64")],function="gamma")],jump("done","r1")),
        block("done",[("x","u64")],[constant("k","u64",17),operation("int.mul.wrap",["x","k"],[("ret","u64")])],ret("ret"))])
    b={"schema":"hepta.hia.program.v8","module":"hia_combined_branch_nested","functions":[wrap,bodies["alpha"],bodies["beta"],bodies["gamma"]],"exports":["hia_branch_nested"]}
    mask=(1<<64)-1;cases1=[];cases2=[]
    for x,y in ((7,11),(0,0),(0,mask),(mask,3),(mask,mask),(0x123456789abcdef,0xfedcba9876543210)):
        for n in (0,1,2,3,17,64):
            first,second=(y,x) if n&1 else (x,y)
            cases1.append({"arguments":[x,y,n],"expected":(first*1000+second+19)&mask})
    values=(0,1,2,3,255,1<<32,1<<63,mask-1,mask)
    for x in values:
        for y in values:
            if x<y:
                p=(x*y-x)&mask;r=(p+y*p)&mask
            else:r=(y*x-y)&mask
            cases2.append({"arguments":[x,y],"expected":r*17&mask})
    return [{"name":"hia_call_loop","type":"u64","document":a,"cases":cases1},{"name":"hia_branch_nested","type":"u64","document":b,"cases":cases2}]
