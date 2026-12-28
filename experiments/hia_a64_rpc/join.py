"""Compose the verified JSON-RPC service and the physical Android archive and hot-history programs."""
from types import SimpleNamespace
import re
from tools.generate_hia_mcp_service import document
from hepta.hia_agent_assembly import render_assembly
import controller as service
import router as audit
import mobile_link
from packet import need

STATE, MEM = service.STATE,service.MEM
SYSCALLS = audit.SYSCALLS
AUDIT = {**audit.ROLES, 15:"history"}
ROLES = {**{k:v for k,v in service.ROLES.items() if k <= 9}, 32:"audit_router",
         **{32+k:"mcp_request_audit_"+role for k,role in AUDIT.items()}}
VALUES = dict(service.AT,FORM=322<<20, REPORT=323<<20, INNER=audit.MEM, LOG=24000)

START = r'''
    if length(w) != MEMORY or length(o) != 1048576 or length(s) < 288:
        return 0
    if get(o, 64) == 11936128518282651045:
        if length(s) == 288:
            if word_load(s,0) < 1 or word_load(s,0) > 3:
                return 0
            fill_range(o,0,TRACE,0)
            put(o,120,1)
            copy_in(s,w,0,FORM,288)
            return launch(o,w)
'''

QUERY = r'''
        if get(o,136) != 0:
            return 0
        put(o,136,op)
        put(w,FORM,choose(op == 3,6,op))
        put(w,FORM+8,limit)
        put(w,FORM+16,after)
        if after != 0:
            cp(w,get(w,S_HISTORY_AFTER),FORM+96,after)
        return launch(o,w)
'''

BRIDGE = r'''
def launch(o:mutbuf,w:mutbuf) -> u32:
    fill_range(w,REPORT,1048576,165)
    put(o,112,1)
    return driver(o)

def driver(o:mutbuf) -> u32:
    return request(o,32,FORM,288,REPORT,1048576,AUDIT,INNER)

def bridge(o:mutbuf,w:mutbuf) -> u32:
    role = get(o,0)
    rc = get(o,8)
    if role != 32 or get(o,144) == 1:
        put(o,144,0)
        put(w,REPORT+8,rc)
        return driver(o)
    if rc == 1:
        task = get(w,REPORT)
        if task == 0 or task > 20:
            return 0
        return request(o,32+task,AUDIT+get(w,REPORT+16),get(w,REPORT+24),AUDIT+get(w,REPORT+32),get(w,REPORT+40),AUDIT+get(w,REPORT+48),get(w,REPORT+56))
    if rc == 2:
        code = get(w,REPORT+88)
        put(o,88,code)
        put(o,144,1)
        i = 0
        while i < 6:
            v = get(w,REPORT+16+i*8)
            if pointer(code,i):
                if v > INNER-65537:
                    return 0
                v = AUDIT+v
            put(o,16+i*8,v)
            i = i+1
        return 2
    if rc < 4096 or rc > 69632:
        return 0
    put(o,112,0)
    if get(o,120) == 1:
        send(w,o,REPORT,0,rc)
        return finish_result(rc)
    send(w,o,REPORT,LOG,4096)
    if get(w,REPORT+264) != 0:
        if rc != 4096:
            return 0
        put(w,2016,1)
    else:
        if rc < 4098:
            return 0
        cp(w,REPORT+4096,HISTORY_REPLY+64,rc-4096)
        put(w,2200,rc-4032)
        put(w,2184,0)
        put(w,2016,0)
    put(w,16,3)
    put(w,0,32)
    put(w,8,0)
    return owner(o,4)
'''

HOT = r'''
        if phase == 3 and mode == 6:
            put(w,16,15)
            put(w,0,0)
            put(w,8,0)
            return next_role(o,w)
        if phase == 4 and mode <= 2:
            return finish(o,w,0)
        if phase == 2 and mode <= 2:
            fill_range(w,NFRAME,4096,0)
            put(w,NFRAME,27)
            put(w,NFRAME+8,4)
            put(w,NFRAME+16,1)
            put(w,NFRAME+64,get(w,136))
            put(w,NFRAME+72,RECORD)
            put(w,NFRAME+80,RECORD)
            put(w,NFRAME+88,choose(mode == 2,1,0))
            put(w,32,1)
            put(w,16,2)
            put(w,0,0)
            put(w,8,0)
            return next_role(o,w)
'''


def replace(raw, key, changed):
    need(raw.count(key)==1,"authoring anchor "+key)
    return raw.replace(key,changed)


def source():
    # Omit all prior in-memory records and projections. The only metadata
    # carried by a JSON-RPC frame is the synthetic owner selection.
    raw = service.SOURCE
    raw = raw[:raw.index("\n    if length(s)")] + START +raw[raw.index("        catalog ="):]
    raw = raw.replace("1120","96")
    a = raw.index("        copy_in(s, w, 32")
    b = raw.index("        return request(o, 9,",a)
    raw = raw[:a]+"        copy_in(s, w, 32, FORM + 32, 64)\n"+raw[b:]
    raw = replace(raw,"    if get(o, 64) >= 496:", "    if get(o,112) == 1:\n        return bridge(o,w)\n    if get(o, 64) >= 360:")
    raw = raw[:raw.index("    if role == 10")] + raw[raw.index("    if role != 1 and role != 4"):]
    a = raw.index("        put(w, A_INPUT + 88")
    b = raw.index("    return 0\n\ndef finish_result",a)
    raw = raw[:a]+QUERY+raw[b:]+BRIDGE
    raw += "\ndef pointer(code:u64,index:u64) -> bool:\n"
    for k,slots in SYSCALLS.items():
        if slots:
            raw += "    if code == "+str(k)+":\n        return "+" or ".join("index == "+str(n) for n in slots)+"\n"
    raw += "    return False\n"
    raw = re.sub(r"\b[A-Z][A-Z0-9_]*\b", lambda m:str(VALUES[m[0]]), raw)
    return render_assembly(document(raw,"persistent_rpc")).encode()


def inner():
    # The test writer saves through both original owners sequentially.
    # A history request first opens the registry, then asks the original
    # history module to establish its own hot directory snapshot.
    raw = replace(audit.SOURCE,"mode > 5","mode > 6")
    raw = replace(raw,"            return io(o,205", "            if get(o,272) == 6:\n                return entry(o,w,11,0,3,0,0)\n            return io(o,205")
    raw = replace(raw,"        if phase == 2:",HOT+"        if phase == 2:")
    raw = replace(raw,"and module != 11 and module != 16","and module != 11 and module != 15 and module != 16")
    raw = replace(raw,"if mode == 4 or mode == 5:","if mode == 4 or mode == 5 or mode == 6:")
    return mobile_link.specialized(audit.source,SOURCE=raw)()


def programs(root,r):
    corpus,_ = r.resume.roster(root)
    return {0:source(), **{k:inner() if k == 32 else corpus[name] for k,name in ROLES.items()}}


def layout():
    special = mobile_link.specialized
    adapter = SimpleNamespace(STATE=STATE,MEM=MEM,ROLES=ROLES,SYSCALLS=SYSCALLS)
    rows = special(mobile_link.rows,router=adapter)
    options = dict(ORDER=[0,*ROLES], COUNT=1+len(ROLES), SIZE=mobile_link.ARENA+MEM-mobile_link.RW, rows=rows)
    runtime = special(mobile_link.runtime,**options)
    return SimpleNamespace(source=special(mobile_link.source,runtime=runtime,**options),
                           expected=special(mobile_link.expected,**options), descriptors=mobile_link.descriptors)
