"""Independent profiles for these exact SSA bodies, GNU-decoded calls and SysV wrapper."""
from collections import Counter
from hashlib import sha256
from itertools import combinations
from struct import unpack_from
from pin import need,sha,ENTRY,PAGE
from inputs import wire
import model
import abi
from abi import load,store,memory
from plan import symbol

def replay(f,interfaces,roots):
    # Build a new proof state per block. Extend the previous small transition
    # algebra for the actual (owner, bool) result of try_new. Keep the old
    # scalar/copy/transfer/call rules unmodified, including view weakening.
    blocks=model.shape(f)
    incoming={f["entry"]:{p["name"]:model.Cap(p["type"],p["name"],None,True)
              for p in f["params"] if p["type"] in model.VIEWS}}
    pending=[f["entry"]]
    counts=Counter()
    while pending:
        label=pending.pop()
        block=blocks[label]
        env=model.parameters(block["params"])
        caps=dict(incoming[label])
        need({k:t for k,t in env.items() if t in model.RESOURCES}=={k:v.typ for k,v in caps.items()},"entry roots")
        effects=set()
        roots.start(f,block,caps,env)
        for ins in block["ops"]:
            if ins["op"]=="buffer.try_new":
                model.fields(ins["attrs"])
                arg,=ins["args"]
                outputs=model.parameters(ins["out"])
                need(model.lookup(arg,env,caps)=="usize" and list(outputs.values())==["buffer","bool"],"try_new")
                owner,_=outputs
                caps[owner]=model.Cap("buffer",owner)
                env.update(outputs)
                effects.add("alloc")
                counts["allocations"]+=1
            else:
                op,target=model.transition(ins,env,caps,interfaces,counts)
                effects.update(op)
                if target:
                    effects.update(interfaces[target][4])
            roots.instruction(ins,env,caps,effects)
        need(effects<=interfaces[f["name"]][4],"declared effects")
        counts["blocks"]+=1
        for edge in model.terminal(f,block,env,caps):
            target,nextcaps=model.transfer(f,edge,blocks,env,caps)
            counts["edges"]+=1
            if target in incoming:
                need(incoming[target]==nextcaps,"join")
            else:
                pending.append(target)
                incoming[target]=nextcaps
    need(set(incoming)==set(blocks),"all blocks")
    return counts

def check_wrapper(ops,target,public=True):
    # Match the entire decoded wrapper including all conditional destinations.
    frame=144 if public else 16
    names=["rdi","rsi","rdx","rcx","r8","r9"]
    seq=["push rbp","mov rbp,rsp","sub rsp,"+hex(frame),load("r11","rsp",0)]
    for i in range(16 if public else 1):
        src="mov rax,"+names[i] if i<6 else load("rax","rbp",16+8*(i-6))
        seq.extend([src,store("rbp",8*i-frame,"rax")])
    def read(k,reg,length=False):
        return load(reg,"rbp",16*k+8*int(length)-frame)
    pairs=[(i,j) for i,j in combinations(range(8),2) if j>=4]
    if public:
        for i in range(8):
            skip=len(seq)+11
            seq.extend([read(i,"rcx",True),"movabs rdx,"+hex(PAGE),"cmp rcx,rdx",("ja",-12),
                        read(i,"rax"),"test rcx,rcx",("je",skip),"test rax,rax",("je",-9),"add rax,rcx",("jb",-6)])
        for i,j in pairs:
            skip=len(seq)+16
            seq.extend([read(i,"rcx",True),"test rcx,rcx",("je",skip),read(j,"rdx",True),"test rdx,rdx",("je",skip),
                        read(i,"rax"),"add rax,rcx",read(j,"rcx"),"cmp rax,rcx",("jbe",skip),"add rcx,rdx",
                        read(i,"rax"),"cmp rcx,rax",("jbe",skip),("jmp",-3)])
    seq.extend(["lea rdi,"+memory("rbp",-frame),"lea rsi,"+memory("rbp",-8),("call",None),load("rax","rbp",-8)])
    if public:
        seq.extend(["shl rax,0x20","shr rax,0x20"])
    seq.extend(["leave","ret"])
    if public:
        for error in range(1,5):
            seq.extend(["movabs rax,"+hex(error<<32),"leave","ret"])
    for i,(expected,(addr,raw,cmd)) in enumerate(zip(seq,ops,strict=True)):
        if type(expected) is str:
            need(cmd==expected,"wrapper operation "+str(i))
        else:
            branch,index=expected
            dest=target if index is None else ops[index][0]
            need(cmd.split()[:2]==[branch,format(dest,"x")] and
                 addr+len(raw)+unpack_from("<i",raw,len(raw)-4)[0]==dest,"wrapper branch "+str(i))
    return dict(frame=frame,words=16 if public else 1,alias_guards=len(pairs) if public else 0,
                extent_guards=8 if public else 0,instructions=len(seq),bytes=sum(len(v) for _,v,_ in ops))

def event_list(fn,names):
    imports={"buffer.try_new":"calloc","owner.drop":"free","buffer.copy_range":"memcpy","buffer.fill_range":"memset"}
    for b in fn["blocks"]:
        for i,op in enumerate(b["ops"]):
            k=op["op"]
            if k in imports or k=="call":
                dst=names[op["attrs"]["function"]] if k=="call" else imports[k]
                yield (fn["name"],b["id"],i),op,dst
    yield (fn["name"],"abort",None),None,"abort"

def check_import(ops,pos,name,op,slots):
    # Match imported arguments, branch destinations for range guards and
    # skips, and both outputs of all allocation paths.
    def arg(i,reg,w=0):
        return load(reg,"rbp",slots[op["args"][i]][w])
    def out(i,w=0):
        return store("rbp",slots[op["out"][i]["name"]][w],"rax")
    def window(start,wanted):
        for ix,item in enumerate(wanted,start):
            cmd=ops[ix][2]
            if type(item) is str:
                need(cmd==item,"import "+name+" "+cmd+" expected "+item)
            else:
                branch,dest=item
                need(cmd.split()[:2]==[branch,format(ops[dest][0],"x")],"import branch "+cmd)
    if name=="abort":
        need(pos==len(ops)-2 and ops[-1][2]=="ud2","abort guard")
    elif name=="free":
        window(pos-3,[arg(0,"rdi"),"test rdi,rdi",("je",pos+1)])
    elif name=="calloc":
        window(pos-7,[arg(0,"rsi"),"test rsi,rsi",("je",pos+9),"movabs r11,0x7fffffffffffffff",
                      "cmp rsi,r11",("ja",pos+16),"movabs rdi,0x1"])
        zero="movabs rax,0x0"
        one="movabs rax,0x1"
        window(pos+1,["test rax,rax",("je",pos+16),out(0),arg(0,"rax"),out(0,1),one,out(1),("jmp",pos+22),
                      zero,out(0),zero,out(0,1),one,out(1),("jmp",pos+22),
                      zero,out(0),zero,out(0,1),zero,out(1)])
    else:
        copy=name=="memcpy"
        need(copy or name=="memset","bulk import")
        n=4 if copy else 2
        want=[]
        for k in range(2 if copy else 1):
            want.extend([arg(k,"rax",1),arg((2 if copy else 1)+k,"rcx"),"cmp rcx,rax",("ja",-2),
                         "sub rax,rcx",arg(n,"rcx"),"cmp rcx,rax",("ja",-2)])
        want.extend([arg(n,"rdx"),"test rdx,rdx",("je",pos+1),arg(0,"rdi")])
        if copy:
            want.extend([arg(1,"rsi"),arg(2,"rax"),"add rdi,rax",arg(3,"rax"),"add rsi,rax"])
        else:
            want.extend([arg(1,"rax"),"add rdi,rax",arg(3,"rsi")])
        window(pos-len(want),want)

def stack_bound(names,frames,adj):
    memo={}
    def visit(k,active):
        need(k not in active,"recursive stack")
        if k not in memo:
            size,chain=max([visit(t,active|{k}) for t in sorted(adj[k])],default=(0,[]))
            memo[k]=(size+16+frames[k],[k]+chain)
        return memo[k]
    size,chain=visit(ENTRY,set())
    need(set(memo)==set(names),"unreachable function")
    return dict(reachable=len(memo),chain=chain,max_core_bytes=size,wrapper_and_core_bytes=size+144+16,
                return_and_saved_rbp_per_frame=16,libc_and_caller_included=False)

def run(groups,text,base,layout,resolved,pieces,frames,fns):
    names={f["name"]:symbol(i) for i,f in enumerate(fns)}
    need(len(names)==len(fns) and list(names)==list(frames),"frames")
    need([p["type"] for p in fns[-2]["params"]]==["readbuf"]*4+["mutbuf"]*4 and
         fns[-2]["returns"]==["u32"] and fns[-2]["name"]==ENTRY,"entry ABI")
    interfaces={f["name"]:model.interface(f) for f in fns}
    counts=Counter()
    roots=abi.Roots()
    for fn in fns:
        counts.update(replay(fn,interfaces,roots))
    adj={k:set() for k in names}
    consumed=set()
    pc=base
    ledger=sha256()
    wrappers={}
    for ordinal,((label,ops),key) in enumerate(zip(groups.items(),pieces,strict=True)):
        start,size=layout[key]
        need(pc==start and label==key and ops,"label")
        positions={p for p,_,_ in ops}
        calls=[]
        returns=[]
        for ix,(addr,raw,op) in enumerate(ops):
            need(pc==addr and text[pc-base:pc-base+len(raw)]==raw,"text bytes")
            pc+=len(raw)
            counts["instructions"]+=1
            m=op.split()[0]
            if m in ("je","jne","jmp","ja","jb","jae","jbe"):
                dest=int(op.split()[1],16)
                need(dest in positions and pc+unpack_from("<i",raw,len(raw)-4)[0]==dest,"local jump")
                counts["branches"]+=1
            elif m=="call":
                need(raw[0]==232 and len(raw)==5,"near call")
                name=op.split()[2].strip("<>").split("@")[0]
                need(pc+unpack_from("<i",raw,1)[0]==int(op.split()[1],16)==resolved[name],"rel32")
                calls.append((ix,addr-start+1,name))
                counts["physical_calls"]+=1
            elif m=="ret":
                returns.append(ix)
            else:
                need(m in {"mov","movabs","movzx","push","lea","add","sub","and","or","xor","test",
                           "cmp","shl","shr","imul","rex","leave","ud2"},"opcode "+m)
                if m=="rex":
                    need(op.split()[1] in {"seta","setae","setb","setbe","sete","setne"} or
                         op.startswith("rex mov BYTE PTR "),"REX")
        need(pc==start+size and [(off,n) for _,off,n in calls]==pieces[key][1],"relocations and size")
        if ordinal>=len(fns):
            need(key in ("signature",ENTRY) and len(calls)==1 and calls[0][2]==names[key],"wrapper target")
            wrappers[key]=check_wrapper(ops,resolved[names[key]],key==ENTRY)
            continue
        f=fns[ordinal]
        name=f["name"]
        body=[m for _,_,m in ops]
        _,values,slots,call_slot,result_slot,frame=abi.signature(f)
        need(key==names[name] and 0<frame==frames[name]<=65536,"frame size")
        first=abi.prologue(f,slots,frame)
        need(body[:len(first)]==first and body[len(first)].startswith("jmp "),"frame intake")
        for ret,val in zip(returns,values,strict=True):
            offset,=slots[val]
            want=[load("r10","rbp",-8),load("rax","rbp",offset),store("r10",0,"rax"),"leave","ret"]
            need(body[ret-4:ret+1]==want,"return site")
            counts["return_sites"]+=1
        for (pos,off,target),(site,op,dst) in zip(calls,event_list(f,names),strict=True):
            need(dst==target,"source callee")
            ledger.update(wire([site,off,target])+b"\n")
            if target not in pieces:
                check_import(ops,pos,target,op,slots)
                counts["import_sites"]+=1
                continue
            before,after,n=abi.pack(op,slots,call_slot,result_slot)
            need(body[pos-len(before):pos]==before and body[pos+1:pos+3]==after,"private staging")
            adj[name].add(op["attrs"]["function"])
            bindings=roots.calls[site]
            need([r[0] for r in bindings]==op["args"] and n==sum(2 if r[2] else 1 for r in bindings) and
                 site not in consumed,"unique call site")
            ledger.update(wire([bindings,before,after])+b"\n")
            consumed.add(site)
            counts["core_sites"]+=1
            counts["argument_words"]+=n
    need(pc==base+len(text) and consumed==set(roots.calls) and set(wrappers)=={"signature",ENTRY},"coverage")
    return dict(counts=dict(counts),stack=stack_bound(names,frames,adj),maximum_frame=max(frames.values()),
                wrappers=wrappers,call_digest=ledger.hexdigest())
