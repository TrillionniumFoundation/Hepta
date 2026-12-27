"""An independent, closed algebra over GNU Intel operands for these ten linked .text sections.

No imports from Hepta or its emitter. Every path includes the wrapper and, if reached, its one
private call. A PLT call to the verified abort slot is terminal under the stated ABI contract.
"""
import re
from profile_v5 import require

REGS = "rax rcx rdx rbx rsp rbp rsi rdi r8 r9 r10 r11 r12 r13 r14 r15".split()
SAVED = ("rbx","rbp","r12","r13","r14","r15")
LOW32 = dict(eax="rax",edx="rdx",r10d="r10",r11d="r11")
CONDITIONS = ("ja","jae","jb","je","jne")


def paths(code,entry):
    pending = [(entry,(),(),())]
    result = []
    while pending:
        pc,stack,trace,choices = pending.pop()
        require(pc in code and pc not in trace and len(trace)<256 and len(pending)+len(result)<64,"acyclic bound")
        follow,op,args = code[pc]
        trace = trace+(pc,)
        if op=="call":
            target = int(args[0])
            if target==-16:
                require(len(stack)==1 and code[follow][1]=="ud2","nonreturning abort")
                result.append((trace,choices,True))
                continue
            require(not stack and target==0,"one local function call")
            stack,follow = (follow,),target
        elif op=="ret":
            if not stack:
                result.append((trace,choices,False))
                continue
            follow,stack = stack[0],()
        elif op=="jmp":
            follow = int(args[0])
        elif op in CONDITIONS:
            pending.append((int(args[0]),stack,trace,choices+(True,)))
            choices += (False,)
        else:
            require(op not in ("ud2","syscall") and not op.startswith("j"),"unexpected terminal")
        pending.append((follow,stack,trace,choices))
    unused = sorted(set(code)-{p for route,_,_ in result for p in route})
    missing = [code[pc][1] for pc in unused]
    require(missing in (["ud2","movabs","leave","ret"],["call","ud2","movabs","leave","ret"])
            and code[unused[-3]][2]==["rax","0x400000000"] and unused[-1]==max(code),
            "only unused trap machinery and single-range alias refusal")
    return result,unused


class Inputs:
    def __init__(self,z):
        self.z = z
        self.ctx = z.Context()
        self.regs = {k:self.word("initial_"+k) for k in REGS}
        self.initial = z.Array("caller",z.BitVecSort(64,self.ctx),z.BitVecSort(8,self.ctx))
        self.codebase = self.word("loaded_text_address")
        self.continuation = self.word("caller_return_address")

    def word(self,name):
        return self.z.BitVec(name,64,ctx=self.ctx)

    def u(self,x):
        return self.z.BitVecVal(x%(1<<64),64,ctx=self.ctx)


def equations(inputs,code,route):
    z,u = inputs.z,inputs.u
    pcs,choices,abort = route
    regs = inputs.regs.copy()
    sp = regs["rsp"]
    stack = {0:inputs.continuation}
    memory = inputs.initial
    caller,active,abi,guards,stack_events = [],[0],[],[],[]
    branch = iter(choices)
    cf,zf = None,None
    input_base = None
    marshalled = []
    def relative(addr):
        offset = z.simplify(addr-sp)
        return offset.as_signed_long() if z.is_bv_value(offset) else None
    def address(operand):
        m = re.fullmatch(r"(?:(?:BYTE|QWORD) PTR )?\[(r[a-z0-9]+)([+-]0x[0-9a-f]+)?\]",operand)
        require(m is not None and m[1] in regs,"address form")
        return z.simplify(regs[m[1]]+u(int(m[2] or "0",0)))
    def stack_word(addr,value=None):
        off,low = relative(addr),relative(regs["rsp"])
        write = value is not None
        require(off is not None and low is not None and off%8==low%8==0 and -16384<=low<=off<=0,
                "active stack interval")
        stack_events.append([pc,low,off,"W" if write else "R"])
        if write:
            require(off not in active,"write to live return address")
            stack[off] = value
        else:
            if off not in stack:
                require(off==low and op=="mov" and args[1]=="QWORD PTR [rsp+0x0]","only fresh frame probes")
                stack[off] = inputs.word("frame_probe_minus_"+str(-off))
            return stack[off]
    def value(operand):
        if operand in regs:
            return regs[operand]
        if operand.startswith(("QWORD PTR ","BYTE PTR ")):
            addr = address(operand)
            size = 1 if operand.startswith("BYTE") else 8
            if relative(addr) is not None:
                require(size==8,"word stack accesses")
                term = stack_word(addr)
                if operand.startswith("QWORD PTR [rdi"):
                    require(input_base is not None and relative(addr)==input_base+8*len(marshalled),
                            "ordered ABI words")
                    marshalled.append(term)
                return term
            require("[rax+0x0]" in operand,"single reviewed data address")
            caller.append((pc,"read",size,addr))
            if size==1:
                return z.ZeroExt(56,z.Select(memory,addr))
            return z.Concat(*(z.Select(memory,addr+u(i)) for i in reversed(range(8))))
        require(re.fullmatch(r"0x[0-9a-f]+",operand),"immediate")
        return u(int(operand,16))
    def cond(opcode):
        require(cf is not None and zf is not None,"condition with defined flags")
        return {"jb":cf,"jae":z.Not(cf),"je":zf,"jne":z.Not(zf),"ja":z.And(z.Not(cf),z.Not(zf))}[opcode]
    for pc in pcs:
        after,op,args = code[pc]
        if op=="push":
            require(args==["rbp"],"frame push")
            regs["rsp"] = z.simplify(regs["rsp"]-8)
            stack_word(regs["rsp"],regs["rbp"])
        elif op=="leave":
            regs["rsp"] = regs["rbp"]
            regs["rbp"] = stack_word(regs["rsp"])
            regs["rsp"] = z.simplify(regs["rsp"]+8)
        elif op=="call":
            abi.append((regs["rsp"] & 15)==0)
            if args==["0"]:
                input_base = relative(regs["rdi"])
                require(input_base is not None and relative(regs["rsi"])==-16,"wrapper pointers")
                before = regs.copy()
            regs["rsp"] = z.simplify(regs["rsp"]-8)
            abi.append((regs["rsp"] & 15)==8)
            stack_word(regs["rsp"],inputs.codebase+u(after))
            active.append(relative(regs["rsp"]))
            continuation = after
        elif op=="ret":
            require(relative(regs["rsp"])==active.pop(),"matching stack depth")
            back = stack_word(regs["rsp"])
            regs["rsp"] = z.simplify(regs["rsp"]+8)
            if active:
                abi.append(back==inputs.codebase+u(continuation))
                abi.extend(regs[k]==before[k] for k in (*SAVED,"rsp"))
            else:
                abi.extend((back==inputs.continuation,regs["rsp"]==sp+8))
                abi.extend(regs[k]==inputs.regs[k] for k in SAVED)
        elif op in ("mov","movabs","movzx"):
            dst,src = args
            if dst.startswith("BYTE PTR "):
                require(dst=="BYTE PTR [rax+0x0]" and src=="cl","byte store")
                addr = address(dst)
                caller.append((pc,"write",1,addr))
                memory = z.Store(memory,addr,z.Extract(7,0,regs["rcx"]))
            elif dst.startswith("QWORD PTR "):
                stack_word(address(dst),value(src))
            elif dst in LOW32:
                regs[LOW32[dst]] = z.simplify(z.ZeroExt(32,z.Extract(31,0,value(src))))
            else:
                require(dst in regs and (op=="movzx")==src.startswith("BYTE PTR "),"word register move")
                regs[dst] = value(src)
        elif op=="lea":
            regs[args[0]] = address(args[1])
        elif op in ("cmp","add","sub","test","and"):
            dst,src = args
            a,b = regs[dst],value(src)
            if op in ("cmp","sub"):
                v,cf = a-b,z.ULT(a,b)
            elif op=="add":
                v,cf = a+b,z.ULT(a+b,a)
            else:
                v,cf = a & b,z.BoolVal(False,ctx=inputs.ctx)
            zf = v==0
            if op not in ("cmp","test"):
                regs[dst] = z.simplify(v)
        elif op in ("shr","shl"):
            dst,raw = args
            amount = int(raw,16)
            require(amount in (32,56),"normalization width")
            regs[dst] = z.simplify(z.LShR(regs[dst],amount) if op=="shr" else regs[dst]<<amount)
            cf,zf = None,None
        elif op in ("sete","setb"):
            require(args==["al"],"low-byte result")
            bit = cond("je" if op=="sete" else "jb")
            regs["rax"] = z.simplify((regs["rax"] & u(-256)) | z.If(bit,u(1),u(0)))
        elif op=="cmovne":
            dst,src = args
            regs[dst] = z.simplify(z.If(cond("jne"),regs[src],regs[dst]))
        elif op in CONDITIONS:
            guards.append(cond(op) if next(branch) else z.Not(cond(op)))
        else:
            require(op=="jmp","unsupported instruction")
    require(next(branch,None) is None and len(active)==(3 if abort else 0),"path completion")
    return dict(path=z.simplify(z.And(*guards)),abort=abort,entered=input_base is not None,
                words=marshalled,access=caller,memory=memory,rax=regs["rax"],abi=abi,stack=stack_events)
