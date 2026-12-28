"""In-process transport for original HIA dispatch, audit session, validation and response programs."""
from types import SimpleNamespace
import join
from join import audit,service,mobile_link,replace
from cases import CATALOG
from packet import need
import json

special = mobile_link.specialized
STATE,MEM = join.STATE,join.MEM
SYSCALLS = {**join.SYSCALLS,172:[]}
ROLES = {**join.ROLES,49:"mcp_request_audit_session",10:"mcp_input_diagnostic",11:"mcp_service_admission",
         12:"sha256_stream",13:"agent_response_schema"}
CONTEXT = json.dumps(dict(host={},profile=dict(catalog_sha256=CATALOG)),sort_keys=True,separators=(",",":")).encode()

ADMIT = r'''
        if mode == 8:
            if get(w,7340032) != 1 or word_load(s,8) > 2:
                return finish(o,w,29)
            put(w,INPUT+32,word_load(s,8))
            copy_in(s,w,32,INPUT+64,64)
            put(w,312,2)
            put(w,0,200)
            put(w,16,0)
            put(w,8,0)
            return next_role(o,w)
        if mode == 7:
            size = word_load(s,8)
            if size == 0 or size > 64:
                return 0
            put(w,INPUT+88,size)
            copy_in(s,w,32,INPUT+128,64)
            copy_in(s,w,96,INPUT+192,size)
            if hex64(w,INPUT+128) == False:
                return 0
            put(w,288,0)
            put(w,296,1)
'''

START_SESSION = r'''
        if stage == 208:
            if rc < 2:
                return finish(o,w,29)
            put(w,304,rc)
            put(w,312,1)
            put(w,16,0)
            put(w,0,100)
            put(w,8,0)
            return next_role(o,w)
'''

SESSION = r'''
    if module == 0 and (mode == 7 or mode == 8):
        count_role(o,17)
        return request(o,17,0,0,PLAN,128,0,STATE)
    if module == 12 and (mode == 7 or mode == 8):
        if get(w,96) != 0:
            return finish(o,w,get(w,96))
        if get(w,384) != 1 or get(w,7340032) != choose(mode == 7,1,0):
            return finish(o,w,29)
        send(w,o,RECORD,4096,256)
        fill_range(o,0,256,0)
        fill_range(o,2816,512,0)
        return 4352
'''


def inner():
    src = replace(audit.SOURCE,"mode < 1 or mode > 5","mode < 4 or mode > 8")
    # Historical metadata requests continue to use phases 4, 5 and 6.
    src = replace(src,"        if mode <= 3:",ADMIT+"        elif mode <= 3:")
    src = replace(src,"        if stage == 201:",START_SESSION+"        if stage == 201:")
    src = replace(src,"            if get(o,272) <= 3:",
                  "            if get(o,272) == 7:\n                return io(o,208,172,0,0,0,0,0)\n            if get(o,272) <= 3:")
    src = replace(src,"            return io(o,205", "            if get(o,272) == 6:\n                return entry(o,w,11,0,3,0,0)\n            return io(o,205")
    src = replace(src,"    if module == 27:",SESSION+"    if module == 27:")
    src = replace(src,"        if phase == 2:",join.HOT+"        if phase == 2:")
    src = replace(src,"and module != 11 and module != 16","and module != 11 and module != 15 and module != 16")
    src = replace(src,"if mode == 4 or mode == 5:","if mode == 4 or mode == 5 or mode == 6:")
    translate = replace(audit.TRANSLATE,"    if number == 228 and mask == 12 and a == 1:",
        "    if number == 228 and mask == 12 and a == 0 and b == TIME and get(w,16) == 0 and get(w,0) == 106:\n"
        "        return io(o,1,113,0,b,0,0,0)\n    if number == 228 and mask == 12 and a == 1:")
    return special(audit.source,SOURCE=src,TRANSLATE=translate)()


def literal(address,raw):
    code = ""
    for i in range(0,len(raw),8):
        code += f"        put(w,{address}+{i},{int.from_bytes(raw[i:i+8],'little')})\n"
    need("1120" not in code,"unambiguous frame-size rewrite")
    return code


BEGIN = r'''
        if op == 1:
            if get(o,136) != 0 or get(w,1992) != 3 or get(w,2000) != 10:
                return 0
            name = get(w,S_TOOL)
            size = get(w,S_TOOL+8)
            if size < 3 or size > 66 or byte(w,name) != 34 or byte(w,name+size-1) != 34:
                return 0
            put(o,136,1)
            put(w,FORM,7)
            put(w,FORM+8,size-2)
            cp(w,name+1,FORM+96,size-2)
            return launch(o,w)
        if op == 2:
            if get(o,136) != 1 or get(w,1992) != 5 or get(w,2000) != 21 or get(w,456) != 1:
                return 0
            put(o,136,2)
            put(w,FORM,8)
            put(w,FORM+8,get(w,464))
            cp(w,REPORT+4096,FORM+32,64)
            return launch(o,w)
'''


RESUME = r'''
    if get(o,136) == 1 or get(o,136) == 2:
        if rc != 4352:
            return 0
        put(w,2016,0)
        put(w,8,0)
        if get(o,136) == 1:
            send(w,o,REPORT,16000,4352)
            if get(o,152) == 1:
                return 32768
            put(w,456,1)
            put(w,16,3)
            put(w,0,10)
            return owner(o,4)
        send(w,o,REPORT,LOG,4352)
        put(w,456,0)
        put(w,16,5)
        put(w,0,21)
        return owner(o,5)
'''


def source():
    raw = replace(service.SOURCE, "        elif code == 1:", """        elif code == 6:
            task = 10
        elif code == 4:
            task = 11
        elif code == 8:
            task = 13
        elif code == 1:""")
    raw = replace(raw,"    if result == 4:", """    if result == 3 and role == 5:
        size = get(w,PLAN)
        if size == 0 or size > 65536:
            return 0
        return request(o,12,131072,size,196608,32,200704,4096)
    if result == 4:""")
    raw = replace(raw,"tool < 13 or tool > 15",
                  "(tool > 3 and tool != 5 and tool < 13) or tool > 15 or tool == 0")
    raw = replace(raw,"        if op < 3",BEGIN+"        if op < 3")
    bridge = replace(join.BRIDGE,"    if get(o,120) == 1:",RESUME+"    if get(o,120) == 1:")
    # Remove the earlier direct fixture ingress entirely.
    start = join.START[:join.START.index("        if length(s) == 288:")]
    start = replace(start,"length(s) < 288","length(s) < 96")
    start += "        if word_load(s,16) > 1 or word_load(s,24) != 0:\n            return 0\n"
    point = "        put(o, 72, TRACE)\n"
    raw = replace(raw,point,point+"        put(o,152,word_load(s,16))\n"+
                  literal("CATALOG_ID",CATALOG.encode())+literal("POLICY",CONTEXT)+
                  "        put(w,S_PIN,270000000)\n        put(w,S_PIN+8,64)\n"+
                  f"        put(w,S_CONTEXT,270001024)\n        put(w,S_CONTEXT+8,{len(CONTEXT)})\n")
    values = dict(join.VALUES,S_TOOL=32768+16*16,S_PIN=32768+31*16,S_CONTEXT=32768+10*16,
                  CATALOG_ID=270000000,POLICY=270001024)
    return special(join.source,service=SimpleNamespace(SOURCE=raw),VALUES=values,START=start,
                   BRIDGE=bridge,SYSCALLS=SYSCALLS)()


def programs(root,r):
    corpus,_ = r.resume.roster(root)
    return {0:source(), **{k:inner() if k==32 else corpus[name] for k,name in ROLES.items()}}


def layout():
    return special(join.layout,ROLES=ROLES,SYSCALLS=SYSCALLS)()
