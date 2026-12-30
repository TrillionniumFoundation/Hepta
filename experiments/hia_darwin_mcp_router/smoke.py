# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check an isolated installation against the separately prepared MCP kit."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from kit import FILES,NATIVE,need


def digest(value):
    return sha256(value).hexdigest()


def verify(fresh,previous):
    names = {"agent.py","mobile_check.py","hia-wire"}
    need({f.name for f in fresh.iterdir()} == names,"files")
    for name in names:
        raw = (fresh/name).read_bytes()
        need(digest(raw) == (NATIVE if name == "hia-wire" else FILES[name]),"identity")
        need(raw == (previous/name).read_bytes(),name)
    exe = fresh/"hia-wire"
    subprocess.run(["/usr/bin/codesign","--verify","--strict",exe],check=True,timeout=30)
    query = b'{"name":"hia_lookup","arguments":{"query":"spec int.add.wrap"}}\n'
    result = subprocess.check_output([sys.executable,"-ISB",fresh/"agent.py",fresh],input=query,timeout=30)
    need(b"int.add.wrap" in result,"lookup")
    demo = subprocess.check_output([exe],input=b"demo",timeout=30)
    core = subprocess.check_output([exe],input=b"@front1\n"+demo,timeout=30)
    def frame(phase,obj):
        return subprocess.check_output([exe],input=b"@rpc-v1\n"+bytes([phase])+
                                       json.dumps(obj).encode()+b"\n",timeout=30)
    intro = frame(0,dict(id="id",jsonrpc="2.0",method="initialize",params={"protocolVersion":"2025-03-26"}))
    note = frame(1,dict(jsonrpc="2.0",method="notifications/initialized"))
    listing = frame(2,dict(id=2,jsonrpc="2.0",method="tools/list"))
    need(intro[:1] == b"\1" and json.loads(intro[88:])["id"] == "id","initialize")
    need(len(note) == 88 and note[0] == 2 and note[8] == 1,"ready")
    need(len(json.loads(listing[88:])["result"]["tools"]) == 4,"discovery")
    generated = frame(2,dict(id=3,jsonrpc="2.0",method="tools/call",
                             params=dict(name="hia_core",arguments={"source":demo.decode()})))
    need(generated[8] == 3 and generated.endswith(demo+core),"native handoff")
    malformed = [(b"@frontX\n"+demo,75),(b"@front1 "+demo,75)]
    for name in (b"@front1\n",b"@m-reg1\n",b"@wcheck\n",b"@rpc-v1\n"):
        malformed.append((name+b" "*1048577,74))
    for req,status in malformed:
        res = subprocess.run([exe],input=req,capture_output=True,timeout=30)
        need(res.returncode == status and not res.stdout and not res.stderr,"refusal")
    return dict(files=sorted(names),native=NATIVE,query=digest(result),example=digest(demo),
                core=digest(core),session=digest(intro+note+listing+generated),refusals=len(malformed),application_executions=0)


if __name__ == "__main__":
    print(json.dumps(verify(*(Path(s).resolve(strict=True) for s in sys.argv[1:])),indent=2,sort_keys=True))
