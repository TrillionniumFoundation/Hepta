# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Assemble the original nine HIA sources from published text. No subprocesses."""
from hashlib import sha256
from pathlib import Path
import re
import sys

STREAM = "6b3ad47a5b29f09e631378eb501c1185c132f5c8f9df2fe0dc7617bba68a443a"


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def apply(src,diff):
    # Exact-position unified hunks only. Never use a path from a patch header.
    old = src.splitlines(keepends=True)
    header1,header2,*rows = diff.splitlines(keepends=True)
    need(header1.startswith(b"--- ") and header2.startswith(b"+++ "),"patch header")
    out,pos,idx = [],0,0
    while idx < len(rows):
        a,n,b,m = re.fullmatch(rb"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@\n",rows[idx]).groups()
        n,m = int(n or 1),int(m or 1)
        start = int(a)-int(n != 0)
        need(pos <= start <= len(old),"hunk offset")
        out.extend(old[pos:start])
        dest = len(out)
        need(int(b) == dest+int(m != 0),"hunk destination")
        pos = start
        idx += 1
        while idx < len(rows) and not rows[idx].startswith(b"@@ "):
            mark,item = rows[idx][:1],rows[idx][1:]
            need(mark in (b" ",b"-",b"+"),"hunk")
            if mark != b"+":
                need(old[pos] == item,"context")
                pos += 1
            if mark != b"-":
                out.append(item)
            idx += 1
        need(pos == start+n and len(out) == dest+m,"hunk length")
    return b"".join(out+old[pos:])


def assemble(root):
    exp = root/"experiments"
    def read(name,file):
        return (exp/("hia_"+name)/file).read_bytes()

    def flat(data):
        head,tail = data.split(b"\n",1)
        return head.rsplit(b" ",1)[0]+b" pipeline_native\n"+tail

    def component(name):
        if name == "emit":
            src = read("arm64_typed_text","emit.hepta.inc")
        else:
            src = read("arm64_runtime_objects",name+".hepta.inc")
        for stage in ("arm64_runtime_owned","arm64_fp_words"):
            src = apply(src,read(stage,name+".patch"))
        return src

    asm = read("a64_cli","cli.hepta")
    for name,diff in (("arm64_expanded_host","cli"),("arm64_regions","extend"),
                      ("arm64_core_json","entry"),("arm64_runtime_objects","assembler")):
        asm = apply(asm,read(name,diff+".patch"))
    bootstrap = root/"examples/hia_bootstrap"
    parts = [
        component("route"),
        read("enum_native","lower.hepta"),
        read("complete_nominal","lower.hepta"),
        flat((bootstrap/"core_admission.hepta").read_bytes()),
        flat(read("x64_additional","version.hepta")),
        component("emit"),
        flat((bootstrap/"assembly_core_frontend.hepta").read_bytes()),
        asm,
        component("writer"),
    ]
    data = b"".join(parts)
    need(sha256(data).hexdigest() == STREAM,"nine-module stream")
    return data


if __name__ == "__main__":
    sys.stdout.buffer.write(assemble(Path(sys.argv[1])))
