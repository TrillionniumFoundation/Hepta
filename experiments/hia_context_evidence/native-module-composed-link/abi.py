"""Decode all .text with GNU objdump. Independently track exact stack and call slots."""
from hashlib import sha256
from collections import Counter
from io import BytesIO
import re
from inputs import need,sha,wire
from plan import symbol

VIEWS={"readbuf","mutbuf"}
TWO=VIEWS|{"buffer"}


class Roots:
    """Bind local capabilities at each static call to a source location."""
    def __init__(self):
        self.calls={}
    def start(self,f,b,caps,env):
        self.here=(f["name"],b["id"])
        self.i=0
    def instruction(self,op,env,caps,need_set):
        if op["op"]=="call":
            key=(*self.here,self.i)
            need(key not in self.calls,"unique call site")
            self.calls[key]=[(x,env[x],caps.get(x)) for x in op["args"]]
        self.i+=1
    def finish(self,*args):
        pass
    def edge(self,*args):
        pass


def decoded(raw):
    current=None
    for line in BytesIO(raw):
        if label:=re.fullmatch(rb"([0-9a-f]+) <(\w+)>:\n",line):
            if current:
                yield current,ops
            current=label[2].decode()
            ops=[]
        elif b"\t" in line:
            addr,octets,description=line.split(b"\t",2)
            data=bytes.fromhex(octets.decode())
            cmd=" ".join(description.decode().split())
            need(current is not None and addr.endswith(b":") and data and cmd,"objdump row")
            ops.append((int(addr[:-1],16),data,cmd))
        else:
            need(not line.strip() or current is None,"unexpected disassembly")
    need(current,"empty disassembly")
    yield current,ops


def memory(reg,delta):
    return "["+reg+("-" if delta<0 else "+")+hex(abs(delta))+"]"


def load(reg,base,offset):
    return "mov "+reg+",QWORD PTR "+memory(base,offset)


def store(base,offset,reg):
    return "mov QWORD PTR "+memory(base,offset)+","+reg


def signature(f):
    """Compute the default no-plan frame in 64-bit words."""
    def width(t):
        return 2 if t in TWO else 1
    def words(params):
        return sum(width(v["type"]) for v in params)
    cursor=8
    slots={}
    staged=1
    edge=1
    calls=[]
    returns=[]
    for b in f["blocks"]:
        edge=max(edge,words(b["params"]))
        for param in b["params"]+[p for op in b["ops"] for p in op["out"]]:
            n=width(param["type"])
            cursor+=8*n
            slots[param["name"]]=list(range(-cursor,-cursor+8*n,8))
        for j,instruction in enumerate(b["ops"]):
            if instruction["op"]=="call":
                need(words(instruction["out"])==1,"scalar call result")
                calls.append((b["id"],j,instruction))
                staged=max(staged,sum(len(slots[k]) for k in instruction["args"]))
        if b["term"]["op"]=="ret":
            ret,=b["term"]["values"]
            returns.append(ret)
    call_slot=-(cursor+8*(edge+staged))
    result_slot=call_slot-8
    frame=((32-result_slot+15)//16)*16
    return calls,returns,slots,call_slot,result_slot,frame


def prologue(f,slots,frame):
    expected=["push rbp","mov rbp,rsp"]
    extent=frame
    while extent:
        part=min(extent,4096)
        expected+=["sub rsp,"+hex(part),load("r11","rsp",0)]
        extent-=part
    expected.append(store("rbp",-8,"rsi"))
    off=0
    for item in f["params"]:
        for slot in slots[item["name"]]:
            expected+=[load("rax","rdi",off),store("rbp",slot,"rax")]
            off+=8
    return expected


def pack(op,slots,call_slot,result_slot):
    before=[]
    i=0
    for name in op["args"]:
        for slot in slots[name]:
            before+=[load("rax","rbp",slot),store("rbp",call_slot+i*8,"rax")]
            i+=1
    before+=["lea rdi,"+memory("rbp",call_slot),"lea rsi,"+memory("rbp",result_slot)]
    out,=op["out"]
    dest,=slots[out["name"]]
    after=[load("rax","rbp",result_slot),store("rbp",dest,"rax")]
    return before,after,i


def verify(disasm,text,base,layout,resolved,pieces,frames,fns,sizes,roots):
    counts=Counter()
    index={f["name"]:i for i,f in enumerate(fns)}
    consumed=set()
    cross=sha256()
    calls=sha256()
    frame_digest=sha256()
    pc=base
    for (label,ops),k in zip(decoded(disasm),pieces,strict=True):
        start,size=layout[k]
        need(label==k and pc==start and ops,"disassembly function order")
        positions={p for p,b,c in ops}
        body=[c for p,b,c in ops]
        reloc=[]
        local=[]
        ret=[]
        for i,(addr,raw,op) in enumerate(ops):
            need(pc==addr and raw==text[pc-base:pc-base+len(raw)],"complete .text bytes")
            pc+=len(raw)
            counts["instructions"]+=1
            mnemonic=op.split()[0]
            if mnemonic.startswith("j"):
                need(int(op.split()[1],16) in positions,"branch escapes function or instruction")
                counts["local_branches"]+=1
            elif mnemonic=="call":
                target=op.split()[2].strip("<>").split("@")[0]
                need(raw[0]==232 and len(raw)==5 and int(op.split()[1],16)==resolved[target],
                     "direct relative call")
                reloc.append((addr-start+1,target))
                if target in pieces:
                    local.append((i,target))
                counts["physical_calls"]+=1
            elif mnemonic=="ret":
                ret.append(i)
            else:
                need(mnemonic in {"mov","movabs","movzx","push","pop","lea","add","sub","and","or","xor","test",
                     "cmp","shl","shr","sar","imul","div","rex","leave","ud2"},"instruction profile "+mnemonic)
                if mnemonic=="rex":
                    need(op.split()[1] in {"seta","setae","setb","setbe","sete","setne"} or op.startswith("rex mov BYTE PTR "),"REX instruction")
        need(pc==start+size and tuple(reloc)==pieces[k][1],"call and function inventory")
        if k not in frames:
            need(len(local)==1 and local[0][1]==symbol(index[k]) and body[-1]=="ret","wrapper target")
            counts["wrappers"]+=1
            continue
        j=int(k.rsplit("_",1)[-1])
        f=fns[j]
        events,returned,slots,call_slot,result_slot,frame=signature(f)
        need(0<frame==frames[k]<=65536,"frame size")
        first=prologue(f,slots,frame)
        need(body[:len(first)]==first and body[len(first)].startswith("jmp "),"argument intake")
        need(body[-1]=="ud2" and reloc[-1][1]=="abort","failure tail")
        frame_digest.update(wire([k,frame,first])+b"\n")
        counts["functions"]+=1
        counts["maximum_frame"]=max(counts["maximum_frame"],frame)
        for value,pos in zip(returned,ret,strict=True):
            source,=slots[value]
            want=[load("r10","rbp",-8),load("rax","rbp",source),store("r10",0,"rax"),"leave","ret"]
            need(body[pos-4:pos+1]==want,"result handback")
            counts["return_sites"]+=1
        for (block,ix,op),(pos,target) in zip(events,local,strict=True):
            site=(f["name"],block,ix)
            dst=index[op["attrs"]["function"]]
            need(target==symbol(dst) and site not in consumed,"owner and unique call site")
            consumed.add(site)
            before,after,n=pack(op,slots,call_slot,result_slot)
            need(body[pos-len(before):pos]==before and body[pos+1:pos+3]==after,"caller staging")
            bindings=roots.calls[site]
            formals=fns[dst]["params"]
            need([v[0] for v in bindings]==op["args"] and len(bindings)==len(formals),"source slots")
            views=0
            for (arg,typ,cap),param in zip(bindings,formals,strict=True):
                need(typ==param["type"] and len(slots[arg])==(2 if typ in VIEWS else 1),"type and width")
                if typ in VIEWS:
                    views+=1
                    need(cap is not None and cap.typ==typ,"live capability")
                else:
                    need(cap is None,"scalar")
            record=wire([site,bindings,target,ops[pos][0]-base,formals,before,after])+b"\n"
            calls.update(record)
            counts["calls"]+=1
            counts["view_arguments"]+=views
            counts["argument_words"]+=n
            if (j<sizes[0])!=(dst<sizes[0]):
                cross.update(record)
                counts["cross_calls"]+=1
                counts["cross_view_arguments"]+=views
                counts["cross_argument_words"]+=n
    need(pc==base+len(text) and consumed==set(roots.calls),"all materialized source call sites")
    return dict(counts=dict(counts),calls=calls.hexdigest(),cross=cross.hexdigest(),prologues=frame_digest.hexdigest())
