"""Explicit native coordinator binding of the construction-only directory.

The selected entry owns the capability and construction claim. The coordinator
pins its original source/tool/build receipt, root and stage identities, then
rechecks the exact durable scratch receipt and physical directories before
publishing the ordinary distribution result. No journal or cold path moves.
"""
from tools.hia_cold_construction_scratch import _change


def extend(text):
    text = _change(text, "advance", "if phase >= 1800 and phase < 1900:",
                   "if (phase >= 1800 and phase < 1900) or (phase >= 2000 and phase < 2020):")
    text = _change(text, "parse_arguments", "    argc = uint(s,8,8)", """    argc = uint(s,8,8)
    setctl(w,100,0)
    if argc >= 11 and argc <= 13:
        cursor = 304
        index = 0
        while index < argc:
            if cursor > 65527:
                return 0
            n = uint(s,cursor,8)
            if n == 0 or n > 8191 or n > 65527-cursor or byte(s,cursor+8+n) != 0:
                return 0
            if index == argc-2 and n == 22 and same_input(s,w,cursor+8,const(182),22) != 0:
                setctl(w,100,1)
            if index == argc-1 and ctl(w,100) != 0:
                copy_input(s,w,path(20),cursor+8,n+1)
                if ascii_path(w,path(20),n,1) == 0:
                    return 0
            cursor = cursor+n+9
            index = index+1
        if ctl(w,100) != 0:
            argc = argc-2""")
    text = _change(text, "parse_arguments", "    i = 0\n    while i < 9:", """    if ctl(w,100) != 0:
        i = 0
        while i < choose(argc == 11,5,4):
            if nested(w,path(i),path(20)) != 0 or nested(w,path(20),path(i)) != 0:
                return 0
            i = i+1
    i = 0
    while i < 9:""")
    text = _change(text, "admission", "        setctl(w,5,0)\n        return resume(s,o,w,11)", """        setctl(w,5,0)
        if ctl(w,100) != 0:
            return open_path(s,o,w,path(20),zlen(w,path(20),8192),18446744073709551516,0,24)
        return resume(s,o,w,11)""")
    text = _change(text, "admission", "\n    return finish(o,w,65)", """
    if p == 24:
        setctl(w,101,get(w,2592))
        return call(o,w,25,5,ctl(w,101),1200,0,0,0,0,12)
    if p == 25:
        if getn(w,1224,4) & 65535 != 16832 or getn(w,1228,4) != get(w,2000):
            return finish(o,w,65)
        i = 0
        while i < 4:
            if same(w,1200,root_record(i),16) != 0:
                return finish(o,w,65)
            i = i+1
        copyw(w,root_record(4),1200,144)
        return resume(s,o,w,11)
    return finish(o,w,65)""", count=1)
    text = _change(text, "job_arguments", "        argc = 7", """        argc = 7
        if ctl(w,100) != 0:
            at = pair(w,at,182,path(20))
            argc = 9""")
    text = _change(text, "receipt_admission", "        if ctl(w,15) == 0:\n            if ctl(w,0) != 0:", """        if ctl(w,15) == 0:
            if ctl(w,100) != 0:
                setctl(w,104,0)
                return load_file(s,o,w,path(5),const(184),18048,0,evidence(60),0,18048,2000)
            if ctl(w,0) != 0:""")
    text = _change(text, "receipt_admission", "\n    return finish(o,w,65)", """
    if p == 2000:
        n = get(w,evidence(60)+8)
        size = zlen(w,path(20),8192)
        if n != 1649+size or get(w,6291456) != @SCRATCH_RECEIPT@ or get(w,6291464) != 1 or get(w,6291472) != n or get(w,6291480) != 7 or get(w,6291488) != ctl(w,7) or get(w,6291496) != size or get(w,6291504) != 180 or get(w,6291512) != 3000000000:
            return finish(o,w,65)
        if same(w,6291520,580064,32) == 0 or same(w,6291552,580096,32) == 0 or same(w,6291968,580000,128) == 0 or zeros(w,6291904,64) == 0 or nonzero(w,6291872) == 0:
            return finish(o,w,65)
        if same(w,6291584,root_record(4),16) == 0 or same(w,6291608,root_record(4)+24,16) == 0 or same(w,6293104,path(20),size+1) == 0:
            return finish(o,w,65)
        if getn(w,evidence(60)+72,4) & 65535 != 33024 or get(w,evidence(60)+64) != 1 or getn(w,evidence(60)+76,4) != get(w,2000):
            return finish(o,w,65)
        copyw(w,560000,6291456,n)
        return call(o,w,2001,3,get(w,evidence(60)),0,0,0,0,0,0)
    if p == 2001:
        return call(o,w,2002,5,ctl(w,101),1200,0,0,0,0,12)
    if p == 2002:
        if same(w,1200,560128,56) == 0 or same(w,1288,560216,32) == 0:
            return finish(o,w,65)
        return open_path(s,o,w,path(20),zlen(w,path(20),8192),18446744073709551516,0,2003)
    if p == 2003:
        setctl(w,102,get(w,2592))
        return call(o,w,2004,5,ctl(w,102),1200,0,0,0,0,12)
    if p == 2004:
        if same(w,1200,560128,56) == 0 or same(w,1288,560216,32) == 0:
            return finish(o,w,65)
        return call(o,w,2005,3,ctl(w,102),0,0,0,0,0,0)
    if p == 2005:
        setctl(w,103,0)
        return resume(s,o,w,2006)
    if p == 2006:
        if ctl(w,103) == 7:
            return load_file(s,o,w,path(20),const(185),64,560416,evidence(61),64,64,2011)
        store(w,path(19),115)
        store(w,path(19)+1,48+ctl(w,103))
        store(w,path(19)+2,0)
        return open_path(s,o,w,path(19),2,ctl(w,101),0,2007)
    if p == 2007:
        setctl(w,102,get(w,2592))
        return call(o,w,2008,5,ctl(w,102),1200,0,0,0,0,12)
    if p == 2008:
        row = 560640+ctl(w,103)*144
        if same(w,1200,row,56) == 0 or same(w,1288,row+88,32) == 0:
            return finish(o,w,65)
        if getn(w,1224,4) & 65535 != 16704 or getn(w,1228,4) != get(w,2000):
            return finish(o,w,65)
        return call(o,w,2009,3,ctl(w,102),0,0,0,0,0,0)
    if p == 2009:
        setctl(w,103,ctl(w,103)+1)
        return resume(s,o,w,2006)
    if p == 2010:
        return resume(s,o,w,2001)
    if p == 2011:
        if getn(w,evidence(61)+72,4) & 65535 != 33024 or get(w,evidence(61)+64) != 1 or getn(w,evidence(61)+76,4) != get(w,2000):
            return finish(o,w,65)
        return call(o,w,2012,3,get(w,evidence(61)),0,0,0,0,0,0)
    if p == 2012:
        return call(o,w,2013,5,ctl(w,101),1200,0,0,0,0,12)
    if p == 2013:
        if same(w,1200,560128,56) == 0 or same(w,1288,560216,32) == 0:
            return finish(o,w,65)
        if ctl(w,104) != 0:
            return resume(s,o,w,1965)
        if ctl(w,0) != 0:
            return resume(s,o,w,1820)
        return resume(s,o,w,1880)
    return finish(o,w,65)""", count=1)
    text = _change(text, "finish_distribution", "        if i == 4:\n            return resume(s,o,w,1965)", """        if i == 4:
            if ctl(w,100) != 0:
                if append_path(w,path(19),path(5),const(184)) == 0:
                    return finish(o,w,65)
                setctl(w,104,1)
                return audit_file(s,o,w,path(19),zlen(w,path(19),8192),18446744073709551516,18048,evidence(60),evidence(60)+16,2010)
            return resume(s,o,w,1965)""")
    text = _change(text, "final_document", "    emit_path(w,155,path(4))\n    emit_byte(w,44)", """    emit_path(w,155,path(4))
    if ctl(w,100) != 0:
        emit_byte(w,44)
        emit_named(w,183)
        emit_byte(w,123)
        emit_path(w,153,path(20))
        emit_byte(w,44)
        if append_path(w,path(19),path(5),const(184)) == 0:
            return 0
        emit_file(w,173,path(19),evidence(60))
        emit_byte(w,125)
    emit_byte(w,44)""")
    return text
