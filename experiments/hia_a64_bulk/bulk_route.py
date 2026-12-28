"""Dispatch a narrow checked request to a HIA local reader using the original normalized arguments."""
from types import SimpleNamespace
import route
import bulk_owner
from route import STATE,MEM,SYSCALLS,special,replace

ROLES = {**route.ROLES,14:"bulk_store"}

IO = r'''
    if role == 14 and result == 7:
        if get(w,0) != 44 or get(w,16) != 4 or get(o,168) < 8:
            return 0
        if get(o,184) == 1:
            return 32768
        put(w,8,0)
        return owner(o,14)
    if role == 14 and result == 1:
        code = get(w,PLAN)
        if code != 174 and code != 56 and code != 80 and code != 63 and code != 79 and code != 57 and code != 64 and code != 82 and code != 38 and code != 113 and code != 32:
            return 0
        put(o,88,code)
        put(o,176,1)
        put(o,168,get(o,168)+1)
        i = 0
        while i < 6:
            v = get(w,PLAN+8+i*8)
            if pointer(code,i) and (v < 325*1048576 or v > 329*1048576-65537):
                return 0
            put(o,16+i*8,v)
            i = i+1
        return 2
'''


def source():
    raw = route.service.SOURCE
    # Preserve the audit trace budget while accounting for every iteration.
    a = raw.index("    pos = 256 +")
    b = raw.index("    if role == 9:")
    trace = "\n".join("    "+line for line in raw[a:b].splitlines())
    raw = raw[:a]+"""    if role == 14:
        j = 0
        while j < 8:
            put(o,192+8*j,get(w,325*1048576+640+8*j))
            j = j+1
        put(o,160,get(w,325*1048576+704))
    if (role != 12 and role != 14) or (get(w,0) != 29 and get(w,0) != 30):
"""+trace+"\n"+raw[b:]
    raw = replace(raw,"    role = get(o, 0)", """    if get(o,176) == 1:
        if get(o,0) != 14 or get(w,16) != 4:
            return 0
        put(o,176,0)
        put(w,8,get(o,8))
        return owner(o,14)
    role = get(o, 0)""")
    raw = replace(raw,"    if role != 1 and role != 4 and role != 5:",
                  "    if role != 1 and role != 4 and role != 5 and role != 14:")
    raw = replace(raw,"    if result == 6:",IO+"    if result == 6:")
    raw = replace(raw,"    if module == 5:", """    if module == 4 and get(w,264) == 3:
        return owner(o,14)
    if module == 5:""")
    # Extend the existing SHA result branch to the local reader.
    def modify(text,key,new):
        new = new.replace("if result == 3 and role == 5:", "if result == 3 and (role == 5 or role == 14):")
        new = new.replace("put(o,152,word_load(s,16))","put(o,184,word_load(s,16))")
        return replace(text,key,new)

    return special(route.source,service=SimpleNamespace(SOURCE=raw),replace=modify)()


def programs(root,r):
    originals,_ = r.resume.roster(root)
    def emit(k,name):
        if k==32:
            return route.inner()
        if k==14:
            return bulk_owner.source()
        return originals[name]
    return {0:source(),**{k:emit(k,name) for k,name in ROLES.items()}}


def layout():
    return special(route.layout,ROLES=ROLES)()
