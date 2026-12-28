"""Recognize equivalent word codecs and retain exact scalar fallback bodies."""
from dataclasses import asdict

from shared import require
from register_core import Literal,Machine,Plan
from recognize import recognize
from compact import compact


class WideCode(Machine):
    def __init__(self,owner):
        super().__init__()
        self.owner=owner

    def op(self,ins,args,dst,width):
        if ins["op"]=="select" and args[1:]==[(Literal(1),),(Literal(0),)]:
            self.copy(dst,args[0][0])
        else:
            super().op(ins,args,dst,width)

    def finish(self):
        for label,arguments in self.owner.fallback:
            self.label(label)
            Plan.inline(self.owner,*arguments)
        code,self.changes=compact(super().finish(),self.labels)
        return code


class WordPlan(Plan):
    def __init__(self,program,entry):
        super().__init__(program,entry)
        self.rules={}
        self.fallback=[]
        self.c=WideCode(self)

    def inline(self,fn,chain,pool,sources,outputs,continuation):
        key=fn["name"]
        if key not in self.rules:
            self.rules[key]=recognize(fn)
        rule=self.rules[key]
        args=fn,chain,pool,sources,outputs,continuation
        if not chain or not rule:
            return super().inline(*args)
        c=self.c
        label=self.label("fallback")
        self.fallback.append((label,args))
        require(len(self.fallback)<=1024,"too many guarded accesses")
        base,count,position=sources[:3]
        index=c.operand(position,14)
        # If size >= width, compare position to size - width. Otherwise
        # force C=1,Z=0. HI routes both failures to the original body.
        c._word(0xf1000000+(rule.size<<10)+(count<<5)+17)
        c._word(0xfa402002+(17<<16)+(index<<5))
        c.branch("gt",label)
        if rule.write:
            r=c.operand(sources[3],15)
            opcode={2:0x78206800,4:0xb8206800,8:0xf8206800}[rule.size]
        else:
            r,=outputs
            opcode={2:0x78606800,4:0xb8606800,8:0xf8606800}[rule.size]
        c._word(opcode+(index<<16)+(base<<5)+r)
        c.label(continuation+"_wide")
        # The caller immediately binds the continuation on fallthrough.
        # The cold scalar path jumps to that same continuation.

    def build(self,key):
        obj,meta=super().build(key)
        meta.update(rules={k:asdict(v) for k,v in self.rules.items() if v},changes=self.c.changes,
                    guarded_sites=len(self.fallback))
        return obj,meta
