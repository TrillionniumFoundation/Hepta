"""Dispatch a narrow checked request to a HIA local reader using the original normalized arguments."""
from types import SimpleNamespace
import route
import read_owner
from route import STATE,MEM,SYSCALLS,special,replace

ROLES = {**route.ROLES,14:"local_read"}

IO = r'''
    if role == 14 and result == 1:
        code = get(w,PLAN)
        if code != 174 and code != 56 and code != 80 and code != 63 and code != 79 and code != 57:
            return 0
        put(o,88,code)
        put(o,176,1)
        put(o,168,get(o,168)+1)
        i = 0
        while i < 6:
            v = get(w,PLAN+8+i*8)
            if pointer(code,i) and (v < 325*1048576 or v > 326*1048576-65537):
                return 0
            put(o,16+i*8,v)
            i = i+1
        return 2
'''


def source():
    raw = route.service.SOURCE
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
        return replace(text,key,new)

    return special(route.source,service=SimpleNamespace(SOURCE=raw),replace=modify)()


def programs(root,r):
    originals,_ = r.resume.roster(root)
    def emit(k,name):
        if k==32:
            return route.inner()
        if k==14:
            return read_owner.source()
        return originals[name]
    return {0:source(),**{k:emit(k,name) for k,name in ROLES.items()}}


def layout():
    return special(route.layout,ROLES=ROLES)()
