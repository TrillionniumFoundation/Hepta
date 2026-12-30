# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Capture the fixed 738-request Linux reference, including the command ledger."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from struct import pack
from types import FunctionType,SimpleNamespace


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def collect(root,host,linux,out):
    sys.path.insert(0,str(host))
    import replay
    rows=[]
    tool=linux/"hia-cross"
    def capture(argv,*args,**kw):
        if argv[-1]!=tool or "input" not in kw:
            raise ValueError("unexpected invocation")
        result=subprocess.run(argv,*args,**kw)
        raw=kw["input"]
        rows.append(pack("<II",len(raw),result.returncode)+hashlib.sha256(result.stdout).digest()+raw)
        return result
    # Use the unchanged test inputs and assertions, observe only the
    # fixed child invocations. Never execute the emitted applications.
    fn=replay.replay
    scope=dict(fn.__globals__,subprocess=SimpleNamespace(run=capture))
    execute=FunctionType(fn.__code__,scope,fn.__name__,fn.__defaults__,fn.__closure__)
    observed=execute(root,tool)
    known=json.loads((host/"cross.json").read_bytes())
    known["live_x86_64"]=False
    if observed!=known or len(rows)!=738:
        raise ValueError("reference")
    data=b"".join(rows)
    out.write_bytes(data)
    print(out.name,len(data),sha(data))


if __name__=="__main__":
    collect(*(Path(s).resolve() for s in sys.argv[1:]))
