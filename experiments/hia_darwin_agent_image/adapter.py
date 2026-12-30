# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Create a new private stdio directory with one exact native command and two Python files."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

HOST = "bb25bfad99dd247f23facd2c52184c781122b5f3bb71e23ce2d87485ad8e5da7"
HELPER = "addc6977cc9f0679c1ec6b5851922b50c19381ddce781b2d7ccf4276e86cd23a"
ADAPTER = "6cfeba222227ac8995c2b102efc025d71a18c0fecb83180f6f2de61762393c70"
NAME = "hia-agent-image"


def checked(path,key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != key:
        raise ValueError(path.name)
    return raw


def source(syntax):
    old = checked(syntax/"agent.py",ADAPTER).decode()
    start = old.index("PINS = {")
    stop = old.index("\nX64, ARM",start)
    pins = {NAME:HOST,"mobile_check.py":HELPER}
    tags = {"hia-cross":b"","frontend":b"@front1\n","mobile-reg":b"@m-reg1\n","wcheck":b"@wcheck\n"}
    spec = "PINS = "+repr(pins)+"\nINPUTS = "+repr(tags)
    changed = old[:start]+spec+old[stop:]
    route = "        tool = pin(self.root, name, PINS[name])"
    if changed.count(route) != 1:
        raise ValueError("native call")
    return changed.replace(route,"""        need(name in INPUTS and len(raw) <= 1 << 20, "native request")
        if name == "hia-cross":
            need(not raw.startswith((b"@", b"HIAMCP07")), "reserved command")
        raw = INPUTS[name]+raw
        tool = pin(self.root, "hia-agent-image", PINS["hia-agent-image"])""").encode()


def install(host,syntax,helper,out):
    checked(host,HOST)
    subprocess.run(["/usr/bin/codesign","--verify","--strict",host],check=True,timeout=30)
    body = source(syntax)
    mobile = checked(helper,HELPER)
    out.mkdir(mode=0o700)
    shutil.copyfile(host,out/NAME)
    (out/NAME).chmod(0o700)
    checked(out/NAME,HOST)
    subprocess.run(["/usr/bin/codesign","--verify","--strict",out/NAME],check=True,timeout=30)
    (out/"agent.py").write_bytes(body)
    (out/"mobile_check.py").write_bytes(mobile)
    return dict(native=HOST,helper=HELPER,agent=sha256(body).hexdigest())


if __name__ == "__main__":
    print(json.dumps(install(*(Path(p).resolve() for p in sys.argv[1:])),sort_keys=True,indent=2))
