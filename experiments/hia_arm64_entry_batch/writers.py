# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Language-only object writers. Check complete buffers including untouched areas."""
import sys
from types import SimpleNamespace
from support import need

CHECKS = {"drive.py":"653439c9fcada891b5339dd2f277bcfcc8f5567ddcb68f8436255c4b14d1a30d",
          "emitters.py":"04b2fb6c9da93e7f6c1581dad1f8a68cbfe9ceba3140eea32a376c99be0a0a22",
          "modules.py":"8f86f1863ca4cedd0cbe30e834d20b95734dcb2f666a5dfd99e62b4b02059e0d"}


class Record:
    def __init__(self,t,i):
        self.idx = "h"+str(i)
        self.path = t.paths[self.idx]
        self.t = t
        self.prior = None
        self.diagnostics = []

    def __call__(self,label,payload,*,out=128,work=4096,initial=b"",saved=b"",denied=False):
        need(payload and len(initial) <= work and len(saved) <= out,"record capacity")
        if saved:
            need(len(saved) == out,"fixed prefill")
            ret = self.t.initialized(self.idx,label,payload,saved,initial.ljust(work,b"\0"),denied)
        else:
            ret = self.t.call(self.idx,label,payload,out,work,initial,negative=denied)
        self.prior = ret[1:]
        return ret

    def expect(self,label,payload,expected,*,code=None,**kwargs):
        n,o,w = self(label,payload,**kwargs)
        need(n == (len(expected) if code is None else code) and o.startswith(expected),(self.idx,label,n))
        return w

    def facts(self,**kwargs):
        self.diagnostics.append(kwargs)


def writers(t):
    source = t.root/"experiments/hia_driver_entries"
    for path,key in CHECKS.items():
        t.c.pin(source/path,key)
    sys.path.insert(0,str(source))
    import drive
    import emitters
    import modules
    # Only the pre-existing packet constructors and host reference checks are used.
    drive.rs = SimpleNamespace(root=t.root,pin=t.c.pin)
    emitters.hosted.cache_clear()
    for group,idx in ((emitters,(198,197,196,453,452)),
                      (modules,(454,451,265,210,213,207,496,499,505,507,506,562,563))):
        checks = group.tests()
        for i in idx:
            session = Record(t,i)
            checks[session.path](session)
            need(session.diagnostics or i == 198,"writer comparison")
