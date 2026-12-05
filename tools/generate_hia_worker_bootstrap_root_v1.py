"""Explicit HIA successor for creating a missing private Worker state root.

The original bootstrap author, policy, adapter and packer are retained in full.
The old normal-operation limit remains 1536. The added root-only transaction
has a separate 8192-action bound derived from the existing 4082-byte argv bound.
Every directory choice and errno transition is HIA; assembly exposes three
bounded mechanical effects and returns the original Linux observations.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_worker_bootstrap_flow import program as parent_program
from tools.generate_hia_worker_describe_flow import flow_source
from tools.generate_hia_worker_inspection_effect import function
from tools.generate_hia_worker_flow_packer import (
    FLOW, PORTS, PEERS, source_packer,
)
ROOT=Path(__file__).resolve().parents[1]
SOURCE="examples/hia_bootstrap/worker_bootstrap_root_v1.hepta"
PACKER="examples/hia_bootstrap/worker_bootstrap_root_v1_packer.hepta"
ROOT_PORTS="tools/hia_worker_root_ports.S"
MEMBER_TABLE="examples/hia_bootstrap/release_member_sources.tsv"
PRODUCT="hia-agent-discovery-bootstrap-root-v1"
MEMBER_TABLE_BYTES=26436
MEMBER_TABLE_SHA256="5d6bb742affa9b24599234d7d78c7737110448ca5d3d1d96c6111d0c60746521"
PARENT="tools/generate_hia_worker_bootstrap_flow.py"
PARENT_BYTES=20870
PARENT_SHA256="7f2e3472bef00da18d619b2bf8ba13c609183375ea051ffaf976407537d79741"

ROOT_POLICY=r'''
def root_issue(o:mutbuf, w:mutbuf, state:u64, op:u64) -> u64:
    calls = get(w, ROOT_ACTIONS)
    if calls >= ROOT_LIMIT:
        return BAD
    put(w, ROOT_ACTIONS, calls + 1)
    return issue(o, w, state, op, 0, 0, 0, 0)

def prepare_root(s:readbuf, o:mutbuf, w:mutbuf, state:u64) -> u64:
    if state == ROOT_NAME_RETAINED:
        if length(s) != 64 or input_word(s, 24) != 0:
            return BAD
        put(w, ROOT_NAMED, 1)
        return issue(o, w, BOUND_ROOT, ROOT_BIND, 0, 0, 0, 0)
    if state == ROOT_CREATED:
        if length(s) != 64:
            return BAD
        status = input_word(s, 24)
        if status == 2 and get(w, ROOT_MODE) == 0:
            put(w, ROOT_MODE, 1)
            put(w, ROOT_CURSOR, 1)
            return root_issue(o, w, ROOT_CAPTURED, ROOT_CAPTURE)
        if status != 0 and status != 17:
            return BAD
        if get(w, ROOT_FINAL) == 1:
            return issue(o, w, BOUND_ROOT, ROOT_BIND, 0, 0, 0, 0)
        return root_issue(o, w, ROOT_CAPTURED, ROOT_CAPTURE)
    if state != ROOT_CAPTURED:
        return BAD
    size = length(s) - 64
    if size < 1 or size > ROOT_MAX or byte(s, 64) != 47:
        return BAD
    if input_word(s, 32) != 0 or input_word(s, 48) != 0:
        return BAD
    previous = get(w, ROOT_LENGTH)
    if previous != 0 and previous != size:
        return BAD
    put(w, ROOT_LENGTH, size)
    index = 0
    while index < size:
        if byte(s, 64 + index) == 0:
            return BAD
        index = index + 1
    end = root_effective_end(s, size)
    if get(w, ROOT_END) != 0 and get(w, ROOT_END) != end:
        return BAD
    put(w, ROOT_END, end)
    if get(w, ROOT_NAMED) == 0:
        put(o, 72, end)
        return root_issue(o, w, ROOT_NAME_RETAINED, ROOT_RETAIN)
    at = end
    if get(w, ROOT_MODE) == 1:
        at = get(w, ROOT_CURSOR)
        if at < 1 or at > end:
            return BAD
        found = False
        while at < end and found == False:
            if byte(s, 64 + at) == 47 and byte(s, 63 + at) != 47:
                found = True
            else:
                at = at + 1
        put(w, ROOT_CURSOR, at + 1)
    final = at == end
    put(w, ROOT_FINAL, choose(final, 1, 0))
    put(o, 72, at)
    put(o, 80, choose(final, 448, 511))
    return root_issue(o, w, ROOT_CREATED, ROOT_MKDIR)

def root_effective_end(s:readbuf, size:u64) -> u64:
    end = size
    searching = True
    while end > 1 and searching:
        if byte(s, 63 + end) == 47:
            end = end - 1
        elif byte(s, 63 + end) == 46 and byte(s, 62 + end) == 47:
            end = end - 2
            if end == 0:
                end = 1
        else:
            searching = False
    return end
'''

def _replace(source,before,after):
    if source.count(before)!=1:
        raise ValueError("complete bootstrap predecessor anchor differs")
    return source.replace(before,after)

def program():
    raw=(ROOT/PARENT).read_bytes()
    if len(raw)!=PARENT_BYTES or sha256(raw).hexdigest()!=PARENT_SHA256:
        raise ValueError("complete original bootstrap author differs")
    source=parent_program()
    old=function(source,"bootstrap")
    new=_replace(old,"    if op != 15 and input_word(s, 24) != 0:",
        "    if op != 15 and op != 14 and op != 29 and input_word(s, 24) != 0:")
    new=_replace(new,"    if state <= 4:",
        "    if state == 26 or state == 27 or state == 28:\n        return prepare_root(s, o, w, state)\n    if state <= 4:")
    source=_replace(source,old,new)
    old=function(source,"bind_storage")
    new=_replace(old,"    if state == 8:\n        if owned_directory(s) == False:",
        "    if state == 8:\n"
        "        if status == 2 and length(s) == 64:\n"
        "            if get(w, 328) != 0:\n"
        "                return 4294967293\n"
        "            put(w, 328, 1)\n"
        "            return root_issue(o, w, 26, 28)\n"
        "        if owned_directory(s) == False:")
    source=_replace(source,old,new)
    old=function(source,"remember_document")
    new=_replace(old,"    return issue(o, w, 8, 14, 0, 0, 0, 0)",
        "    return root_issue(o, w, 26, 28)")
    source=_replace(source,old,new)
    old=function(source,"issue")
    new=_replace(old,"    if seq > 1536:",
        "    root_actions = get(w, 296)\n"
        "    if root_actions > 8192 or root_actions > seq or seq - root_actions > 1536:")
    source=_replace(source,old,new)
    constants=dict(BAD=4294967293,ROOT_ACTIONS=296,ROOT_LIMIT=8192,
        ROOT_MODE=304,ROOT_CURSOR=280,ROOT_FINAL=312,ROOT_LENGTH=288,ROOT_END=320,
        ROOT_MAX=4082,ROOT_CAPTURED=26,ROOT_CREATED=27,ROOT_CAPTURE=28,ROOT_MKDIR=29,
        ROOT_NAME_RETAINED=28,ROOT_RETAIN=30,ROOT_NAMED=336,
        BOUND_ROOT=8,ROOT_BIND=14)
    return source+"\n"+flow_source(ROOT_POLICY,(),constants)

def adapter_flow():
    source=(ROOT/FLOW).read_bytes()
    anchor=b" cmp rax, 17\n je .Lboot_check\n .endif"
    replacement=(b" cmp rax, 17\n je .Lboot_check\n"
        b" cmp rax, 28\n je .Lboot_root_argument\n"
        b" cmp rax, 29\n je .Lboot_root_prefix\n"
        b" cmp rax, 30\n je .Lboot_root_retain\n .endif")
    if source.count(anchor)!=1:raise ValueError("original bootstrap dispatch differs")
    source=source.replace(anchor,replacement)
    anchor=b".Lboot_open_root:\n mov eax, 257\n syscall\n cmp rax, -4\n je .Lboot_open_root\n cmp rax, 3\n jl .Lrefused"
    replacement=anchor.replace(b" jl .Lrefused",b" jl .Lboot_root_error")
    if source.count(anchor)!=1:raise ValueError("original root observation differs")
    source=source.replace(anchor,replacement)
    for old,new in (
        (b".Lboot_bind:\n mov edi, -100\n mov rsi, [r15+16]",
         b".Lboot_bind:\n cmp QWORD PTR [rbp+ROOT_PATH_BYTES], 0\n je .Lrefused\n mov edi, -100\n lea rsi, [rbp+ROOT_PATH]"),
        (b".Lboot_check:\n mov edi, -100\n mov rsi, [r15+16]",
         b".Lboot_check:\n mov edi, -100\n lea rsi, [rbp+ROOT_PATH]"),
    ):
        if source.count(old)!=1:raise ValueError("original root pathname boundary differs")
        source=source.replace(old,new)
    return source+b"\n"+(ROOT/ROOT_PORTS).read_bytes()

def member_table(raw):
    row=(PRODUCT+"\t"+Path(PACKER).name+"\t"+PRODUCT+".hepta="+Path(SOURCE).name+"\n").encode("ascii")
    lines=raw.splitlines(keepends=True)
    if raw.endswith(row):
        if not lines[0].startswith(b"members\t"):
            raise ValueError("native member header changed")
        count=int(lines[0].split(b"\t")[1])
        previous=b"members\t"+str(count-1).encode()+b"\n"+b"".join(lines[1:-1])
    else:
        previous=raw
    if len(previous)!=MEMBER_TABLE_BYTES or sha256(previous).hexdigest()!=MEMBER_TABLE_SHA256:
        raise ValueError("complete original native member domain changed")
    old=previous.splitlines(keepends=True)
    count=int(old[0].split(b"\t")[1])
    if len(old)!=count+1 or count+1>256 or any(line.split(b"\t",1)[0]==PRODUCT.encode()for line in old[1:]):
        raise ValueError("native bootstrap member inventory is not exact")
    return b"members\t"+str(count+1).encode()+b"\n"+b"".join(old[1:])+row

def outputs():
    policy=render_assembly(document(program(),Path(SOURCE).stem)).encode()
    packer=render_assembly(source_packer(
        adapter_flow(),(ROOT/PORTS).read_bytes(),PACKER,kind="discovery-bootstrap",
        peers=(ROOT/PEERS).read_bytes())).encode()
    return {SOURCE:policy,PACKER:packer,MEMBER_TABLE:member_table((ROOT/MEMBER_TABLE).read_bytes())}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--check",action="store_true")
    a=p.parse_args();result={}
    for name,raw in outputs().items():
        path=ROOT/name
        if a.check:
            if path.read_bytes()!=raw:raise ValueError("bootstrap root successor source is stale")
        else:path.write_bytes(raw)
        result[name]={"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
    print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
