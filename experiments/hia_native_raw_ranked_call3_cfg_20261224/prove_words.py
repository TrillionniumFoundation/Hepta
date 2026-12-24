"""Independently prove actual HCFG6402 pure single-block ranked call words; no target execution."""
if not __debug__:raise SystemExit("qualification requires active assertions")
from pathlib import Path
from hashlib import sha256
import argparse,json,os,struct,sys,subprocess,select,resource,time,shutil,ctypes,importlib.util
H=Path(__file__).resolve().parent
def sha(b):return sha256(b).hexdigest()
def psha(p):return sha(p.read_bytes())
def save(p,x):p.write_text(json.dumps(x,sort_keys=True,indent=2)+"\n")
def req(x,msg):
    if not x:raise ValueError(msg)
def loadmod(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def sx(v,n):return v-(1<<n) if v&(1<<(n-1)) else v
def bv(x):return f"(_ bv{x} 64)"
def arithmetic(op,a,b):
    k={"int.add.wrap":"bvadd","int.sub.wrap":"bvsub","int.mul.wrap":"bvmul"}[op];return f"({k} {a} {b})"
class Solver:
    def __init__(self):
        p=Path("/lib/x86_64-linux-gnu/libz3.so.4");self.pin=psha(p);req(self.pin=="7accc397d4ac387468b09489bdaff9d82bfac4ca6a7e339b8fbb2167edf9c1c0","exact system Z3")
        z=self.z=ctypes.CDLL(str(p));z.Z3_get_full_version.restype=ctypes.c_char_p;self.version=z.Z3_get_full_version().decode()
        z.Z3_mk_config.restype=ctypes.c_void_p;z.Z3_mk_context.argtypes=[ctypes.c_void_p];z.Z3_mk_context.restype=ctypes.c_void_p
        z.Z3_del_config.argtypes=[ctypes.c_void_p];z.Z3_del_context.argtypes=[ctypes.c_void_p];z.Z3_eval_smtlib2_string.argtypes=[ctypes.c_void_p,ctypes.c_char_p];z.Z3_eval_smtlib2_string.restype=ctypes.c_char_p
    def proof(self,got,want,guard="true"):
        q=("(set-logic QF_BV)\n(set-option :timeout 5000)\n"+"".join(f"(declare-const {x} (_ BitVec 64))\n" for x in "abcd")+f"(assert (and {guard} (not (= {got} {want}))))\n(check-sat)\n").encode()
        c=self.z.Z3_mk_config();ctx=self.z.Z3_mk_context(c);self.z.Z3_del_config(c)
        try:result=self.z.Z3_eval_smtlib2_string(ctx,q).decode().strip()
        finally:self.z.Z3_del_context(ctx)
        return result,q

def prove(solver,c,text):
    fs=c.as_dict()["functions"];req(len(fs)==3 and all(len(f["blocks"])==1 and len(f["params"])==2 for f in fs),"closed three-function shape")
    words=struct.unpack("<"+"I"*(len(text)//4),text);req(len(text)==864,"exact actual HCFG6402 text")
    offsets={f["name"]:i*288 for i,f in enumerate(fs)};names={f["name"]:i for i,f in enumerate(fs)}
    proofs=[]
    def obligation(got,want,label):
        result,q=solver.proof(got,want);req(result=="unsat",(label,result));proofs.append({"kind":label,"result":result,"query":q.decode(),"query_sha256":sha(q)})
    def core(fn,args):
        b=fs[fn]["blocks"][0];env={p["name"]:v for p,v in zip(b["params"],args)};calls=[]
        for o in b["ops"]:
            a=[env[x] for x in o["args"]]
            if o["op"]=="call":
                callee=names[o["attrs"]["function"]];req(callee>fn,"original exact downward rank")
                calls.append((callee,a));v=core(callee,a)[0]
            else:v=arithmetic(o["op"],*a)
            env[o["out"][0]["name"]]=v
        return env[b["term"]["values"][0]],calls
    def actual(fn,args):
        at=fn*288;end=at+288
        expected={at+32+24*j+16:names[o["attrs"]["function"]] for j,o in enumerate(fs[fn]["blocks"][0]["ops"]) if o["op"]=="call"}
        req(words[at//4:at//4+8]==(0xd10143ff,0xf90023fe,0xf90003e0,0xf90007e1,0xd503201f,0xd503201f,0x14000002,0xd503201f),"exact actual 80-byte frame, argument stores, LR and block entry")
        pc=at+32;regs={};slots={0:args[0],1:args[1],8:"originalLR"};frame=80;calls=[];sites=[];steps=0
        while pc<end and steps<64:
            steps+=1;w=words[pc//4];reg=w&31
            if w==0xd503201f:pass
            elif w&0xffc003e0 in (0xf90003e0,0xf94003e0):
                slot=(w>>10)&4095;req(frame==80 and slot<=8 and reg in (0,1,9,10,11,30) and (slot==8)==(reg==30),"closed exact private register/frame")
                if w&0xffc003e0==0xf90003e0:
                    req(slot!=8 and reg in regs,"no overwrite saved LR or poisoned register");slots[slot]=regs[reg]
                else:req(slot in slots,"defined private slot");regs[reg]=slots[slot]
            elif w in (0x8b0a012b,0xcb0a012b,0x9b0a7d2b):
                regs[11]=arithmetic({0x8b0a012b:"int.add.wrap",0xcb0a012b:"int.sub.wrap",0x9b0a7d2b:"int.mul.wrap"}[w],regs[9],regs[10])
            elif w>>26==37:
                dest=pc+4*sx(w&0x3ffffff,26)
                req(pc in expected and pc not in sites and expected[pc]>fn and dest==offsets[fs[expected[pc]]["name"]] and frame==80 and slots[8]=="originalLR","exact actual ordered BL downward rank/site and saved LR")
                callee=expected[pc];a=[regs[0],regs[1]];calls.append((callee,a));sites.append(pc);v,_=actual(callee,a);regs={0:v,30:pc+4}
            elif w==0x910143ff:req(frame==80,"actual frame restore");frame=0
            elif w==0xd65f03c0:
                req(frame==0 and regs[30]=="originalLR" and sites==sorted(expected),"actual original LR/SP restored and complete ordered call site roster")
                req(all(x==0xd503201f for x in words[pc//4+1:end//4]),"exact unreachable NOP padding")
                return regs[0],calls
            else:raise ValueError("unrecognized actual word "+hex(w))
            pc+=4
        raise ValueError("actual block path no return")
    for fn in (2,1,0):
        g,actual_calls=actual(fn,["a","b"]);w,core_calls=core(fn,["a","b"])
        req(len(actual_calls)==len(core_calls)==2-fn,"exact actual call count")
        for j,((ta,ac),(tc,co)) in enumerate(zip(actual_calls,core_calls)):
            req(ta==tc,"exact ordered callee rank")
            for k,(x,y) in enumerate(zip(ac,co)):obligation(x,y,f"function{fn}_call{j}_arg{k}")
        obligation(g,w,f"function{fn}_return")
    return proofs
