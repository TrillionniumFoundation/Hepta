# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Bounded, memory-only inspection of two fixed, typed Core programs."""
from hashlib import sha256
from hepta.hia_program_runtime import _Machine, _Owner, _View, _underlying

ARENA = (4 << 20)-16
ALLOWED = set("""bit.and bit.or bit.xor bool.and bool.or borrow.mut borrow.read
buffer.copy buffer.copy_range buffer.fill_range buffer.len buffer.load buffer.load.u64.le
buffer.move_within buffer.store buffer.store.u64.le buffer.try_new call compare.eq
compare.ge compare.gt compare.le compare.lt compare.ne const int.add.wrap int.cast
int.mul.wrap int.shl.checked int.shr.checked int.sub.wrap loan.end owner.drop select
int.div.checked int.rem.checked""".split())


def need(ok,label):
    if not ok:
        raise ValueError(label)


def digest(value):
    return sha256(value).hexdigest()


def review(program):
    doc = program.as_dict()
    f0 = doc["functions"][0]
    need(f0["name"] == "f0" and f0["returns"] == ["u32"] and
         [p["type"] for p in f0["params"]] == ["readbuf","mutbuf","mutbuf"],"entry")
    frames = {}
    for fn in doc["functions"]:
        need(set(fn["effects"]) <= {"read","write","trap","alloc"},"effects")
        n = 0
        for b in fn["blocks"]:
            need(b["term"]["op"] in ("jump","branch","ret","trap"),"terminator")
            n += len(b["params"])
            for ins in b["ops"]:
                need(ins["op"] in ALLOWED,"instruction")
                n += len(ins["out"])
        frames[fn["name"]] = (1024+16*n+4095)//4096
    return frames


class Traced(_Machine):
    def __init__(self,program,frames,limit,quota):
        super().__init__(program,3_000_000,limit,None,128)
        self.frames = frames
        self.quota = quota
        self.trace = []
        self.current = []
        self.pages = self.max_pages = self.charged = 0

    def invoke(self,fn,args,depth=0):
        name = fn["name"]
        self.current.append(name)
        self.pages += self.frames[name]
        self.max_pages = max(self.max_pages,self.pages)
        try:
            return super().invoke(fn,args,depth)
        finally:
            self.pages -= self.frames[name]
            self.current.pop()

    def allocate(self,size,optional):
        need(optional and len(self.trace) < 2048,"allocation profile")
        if self.quota is not None and size > self.quota-self.charged:
            self.allocation_fail_at = self.allocation_attempts+1
        else:
            self.allocation_fail_at = None
        owner,success = super().allocate(size,optional)
        self.charged += len(owner.data)
        self.trace.append(("new",owner.ident,size,success,self.current[-1]))
        return owner,success

    def drop(self,owner):
        target = _underlying(owner)
        self.trace.append(("drop",target.ident,len(target.data),True,self.current[-1]))
        return super().drop(owner)


def observe(program,frames,payload,limit,quota=None):
    vm = Traced(program,frames,limit,quota)
    regions = [bytearray(payload),bytearray(65536),bytearray(65536)]
    args = [_View(_Owner(-i-1,region),i!=0) for i,region in enumerate(regions)]
    status, = vm.invoke(vm.functions["f0"],args)
    facts = vm.resources()
    need(regions[0] == payload and not any(v for k,v in facts.items() if k.startswith("live_")),"unbalanced")
    need(facts["owners_created"] == facts["owners_dropped"] and
         facts["loans_started"] == facts["loans_ended"] and not vm.pages,"lifetimes")
    return dict(status=status,output=bytes(regions[1]),work=bytes(regions[2]),steps=vm.steps,trace=vm.trace,
                consumed=vm.charged,frame_pages=vm.max_pages,resources=facts)
