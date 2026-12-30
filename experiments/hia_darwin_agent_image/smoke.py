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
    names = {"agent.py","mobile_check.py","hia-agent-image"}
    need({f.name for f in fresh.iterdir()} == names,"files")
    for name in names:
        raw = (fresh/name).read_bytes()
        need(digest(raw) == (NATIVE if name == "hia-agent-image" else FILES[name]),"identity")
        need(raw == (previous/name).read_bytes(),name)
    exe = fresh/"hia-agent-image"
    subprocess.run(["/usr/bin/codesign","--verify","--strict",exe],check=True,timeout=30)
    query = b'{"name":"hia_lookup","arguments":{"query":"spec int.add.wrap"}}\n'
    result = subprocess.check_output([sys.executable,"-ISB",fresh/"agent.py",fresh],input=query,timeout=30)
    need(b"int.add.wrap" in result,"lookup")
    demo = subprocess.check_output([exe],input=b"demo",timeout=30)
    core = subprocess.check_output([exe],input=b"@front1\n"+demo,timeout=30)
    malformed = [(b"@frontX\n"+demo,75),(b"@front1 "+demo,75)]
    for name in (b"@front1\n",b"@m-reg1\n",b"@wcheck\n"):
        malformed.append((name+b" "*1048577,74))
    for req,status in malformed:
        res = subprocess.run([exe],input=req,capture_output=True,timeout=30)
        need(res.returncode == status and not res.stdout and not res.stderr,"refusal")
    return dict(files=sorted(names),native=NATIVE,query=digest(result),example=digest(demo),
                core=digest(core),refusals=len(malformed),application_executions=0)


if __name__ == "__main__":
    print(json.dumps(verify(*(Path(s).resolve(strict=True) for s in sys.argv[1:])),indent=2,sort_keys=True))
