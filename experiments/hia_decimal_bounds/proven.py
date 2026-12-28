"""Experimental elimination of checks proven on all incoming Core edges."""
from dataclasses import asdict
from location import require
from register_core import Plan
from wide import WideCode
from ranges import Certificate


class CheckedCode(WideCode):
    def op(self,ins,args,dst,width):
        cert=self.owner.certificate
        if id(ins) in cert.byte_sites:
            require(cert.validated and ins["op"]=="buffer.load","unauthorized access")
            addr=self.operand(args[1][0],16)
            self._word(0x38606800+(addr<<16)+(args[0][0]<<5)+dst)
            self.owner.used.append(id(ins))
        else:
            super().op(ins,args,dst,width)


class ProvenPlan(Plan):
    def __init__(self,program,entry):
        super().__init__(program,entry)
        self.fallback=[]
        self.used=[]
        self.call_count=0
        self.c=CheckedCode(self)

    def inline(self,fn,chain,pool,sources,outputs,continuation):
        cert=self.certificate
        require(cert.validated,"unproven graph")
        if not chain:
            return super().inline(fn,chain,pool,sources,outputs,continuation)
        require(chain==(self.main["name"],),"unproved nested helper")
        rule=cert.calls[fn["name"]]
        c=self.c
        base,count,position=sources[:3]
        index=c.operand(position,14)
        if rule.write:
            r=c.operand(sources[3],15)
            op={2:0x78206800,4:0xb8206800,8:0xf8206800}[rule.size]
        else:
            r,=outputs
            op={2:0x78606800,4:0xb8606800,8:0xf8606800}[rule.size]
        c._word(op+(index<<16)+(base<<5)+r)
        self.call_count+=1

    def build(self,key):
        self.certificate=Certificate(self)
        self.evidence=self.certificate.check()
        obj,meta=super().build(key)
        require(set(self.used)==self.certificate.byte_sites and
                self.call_count+len(self.used)==len(self.certificate.buffer_proofs),"missing access binding")
        meta.update(rules={k:asdict(v) for k,v in self.certificate.calls.items()},changes=self.c.changes,
                    verified_sites=len(self.certificate.buffer_proofs))
        return obj,meta
