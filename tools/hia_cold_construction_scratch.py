"""Author the explicit seven-stage construction scratch directory capability.

Only temporary publication files and child cwd use this capability. The original
journal FD, receipts, installed tools, deadlines and every original fsync remain
owned by the durable output. This is a native policy extension, not a hosted
construction implementation. The post-cold bootstrap explicitly retains the
predecessor policy.

Private workspace: controls 840000..840800, stage stats 842000..851216,
path 860000..868192, getdents buffer 880000..896384, receipt 900000..918048,
readback 920000..938048. The sealed transport uses 7340032..7348736.
"""
import ast
import re
import struct

ENABLED = 840000
ROOT_FD = 840008
PATH_LENGTH = 840016
STAGE_FD = 840024
ROOT_STAT = 840256
CLAIM_STAT = 840416
STAGE_STATS = 842000
PATH_BUFFER = 860000
RECEIPT_BUFFER = 900000
DESCRIPTOR_BYTES = 8704
MAX_RECEIPT_BYTES = 18048
CLAIM_NAME = b"construction.claim"
RECEIPT_NAME = b"construction-scratch.receipt"


def _function(text, name):
    parsed = ast.parse(re.sub(r"@([A-Z0-9_]+)@", r"\1", text))
    found = [node for node in parsed.body
             if isinstance(node, ast.FunctionDef) and node.name == name]
    if len(found) != 1:
        raise ValueError("scratch extension requires one original function: " + name)
    node = found[0]
    return "\n".join(text.splitlines()[node.lineno - 1:node.end_lineno])


def _change(text, name, before, after, *, count=1):
    original = _function(text, name)
    if original.count(before) != count:
        raise ValueError("scratch extension predecessor differs: " + name)
    return text.replace(original, original.replace(before, after), 1)


NATIVE = r'''
def construction_scratch(s:readbuf,o:mutbuf,w:mutbuf,p:u64,r:u64) -> u32:
    if p >= 1900:
        return scratch_scan(s,o,w,p,r)
    if p < 1750:
        return scratch_admission(s,o,w,p,r)
    if p < 1800:
        return scratch_transport(s,o,w,p,r)
    if p < 1820:
        return scratch_stage(s,o,w,p,r)
    if p < 1830 or (p >= 1840 and p < 1850):
        return scratch_terminal(s,o,w,p,r)
    return scratch_receipt(s,o,w,p,r)

def scratch_overlap(w:mutbuf,a:u64,an:u64,b:u64,bn:u64) -> u64:
    n = minimum(an,bn)
    if same(w,a,b,n) == 0:
        return 0
    return choose(an == bn or byte(w,choose(an < bn,b,a)+n) == 47,1,0)

def scratch_identity(w:mutbuf,row:u64) -> u64:
    return choose(same(w,1200,row,16) != 0 and same(w,1224,row+24,16) != 0,1,0)

def scratch_stable(w:mutbuf,row:u64) -> u64:
    return choose(same(w,1200,row,56) != 0 and same(w,1288,row+88,32) != 0,1,0)

def scratch_scan_start(o:mutbuf,w:mutbuf,fd:u64,mode:u64,after:u64) -> u32:
    put(w,840080,fd)
    put(w,840088,mode)
    put(w,840072,after)
    put(w,840096,0)
    put(w,840104,0)
    put(w,840112,0)
    return call(o,w,1900,8,fd,0,0,0,0,0,0)

def scratch_scan(s:readbuf,o:mutbuf,w:mutbuf,p:u64,r:u64) -> u32:
    if failed(r):
        return finish(o,w,74)
    if p == 1900:
        if r != 0:
            return finish(o,w,65)
        return call(o,w,1901,217,get(w,840080),880000,16384,0,0,0,12)
    if p != 1901 or r > 16384:
        return finish(o,w,65)
    if r == 0:
        if get(w,840112) != 3:
            return finish(o,w,65)
        if get(w,840088) == 1:
            expected = 18446744073709551615
            if get(w,2136) < 64:
                expected = (1 << get(w,2136))-1
            if get(w,840096) != expected or get(w,840104) != 1:
                return finish(o,w,65)
        return resume(s,o,w,get(w,840072))
    at = 0
    while at < r:
        if r-at < 24:
            return finish(o,w,65)
        size = getn(w,880000+at+16,2)
        if size < 24 or size > r-at:
            return finish(o,w,65)
        n = 0
        while n < size-19 and byte(w,880000+at+19+n) != 0:
            n = n+1
        if n == 0 or n == size-19:
            return finish(o,w,65)
        name = 880000+at+19
        if n == 1 and byte(w,name) == 46:
            if get(w,840112) & 1 != 0:
                return finish(o,w,65)
            put(w,840112,get(w,840112)|1)
        elif n == 2 and byte(w,name) == 46 and byte(w,name+1) == 46:
            if get(w,840112) & 2 != 0:
                return finish(o,w,65)
            put(w,840112,get(w,840112)|2)
        elif get(w,840088) != 1:
            return finish(o,w,65)
        elif n == 18 and same(w,name,61920,18) != 0:
            if get(w,840104) != 0:
                return finish(o,w,65)
            put(w,840104,1)
        else:
            if n < 2 or n > 3 or byte(w,name) != 115:
                return finish(o,w,65)
            if n == 3 and byte(w,name+1) == 48:
                return finish(o,w,65)
            value = 0
            i = 1
            while i < n:
                ch = byte(w,name+i)
                if ch < 48 or ch > 57:
                    return finish(o,w,65)
                value = value*10+ch-48
                i = i+1
            if value >= get(w,2136) or get(w,840096) & (1 << value) != 0:
                return finish(o,w,65)
            put(w,840096,get(w,840096)|(1 << value))
        at = at+size
    return call(o,w,1901,217,get(w,840080),880000,16384,0,0,0,12)

def scratch_admission(s:readbuf,o:mutbuf,w:mutbuf,p:u64,r:u64) -> u32:
    if failed(r):
        return finish(o,w,74)
    if p == 1700:
        put(w,840008,get(w,2592))
        return call(o,w,1701,5,get(w,840008),1200,0,0,0,0,12)
    if p == 1701:
        if private_directory(w) == 0:
            return finish(o,w,65)
        copyw(w,840256,1200,144)
        put(w,840128,0)
        return call(o,w,1702,5,get(w,2040),1200,0,0,0,0,12)
    if p == 1702:
        if same(w,1200,840256,16) != 0:
            return finish(o,w,65)
        index = get(w,840128)+1
        put(w,840128,index)
        if index < 3:
            return call(o,w,1702,5,get(w,2040+index*8),1200,0,0,0,0,12)
        return scratch_scan_start(o,w,get(w,840008),0,1703)
    if p == 1703:
        return call(o,w,1704,257,get(w,840008),61920,655554,384,0,0,12)
    if p == 1704:
        if r < 3:
            return finish(o,w,74)
        put(w,840064,r)
        fill_range(w,900000,64,0)
        put(w,900000,@SCRATCH_CLAIM@)
        put(w,900008,1)
        put(w,900016,get(w,2008))
        put(w,900024,get(w,840256))
        put(w,900032,get(w,840264))
        put(w,900040,get(w,2000))
        put(w,900048,448)
        return writing(o,w,r,900000,64,1705)
    if p == 1705:
        return call(o,w,1706,91,get(w,840064),256,0,0,0,0,0)
    if p == 1706:
        return call(o,w,1707,74,get(w,840064),0,0,0,0,0,0)
    if p == 1707:
        return call(o,w,1708,5,get(w,840064),1200,0,0,0,0,12)
    if p == 1708:
        if getn(w,1224,4) & 65535 != 33024 or getn(w,1228,4) != get(w,2000) or get(w,1216) != 1 or get(w,1248) != 64:
            return finish(o,w,65)
        copyw(w,840416,1200,144)
        return hash_view(o,w,get(w,840064),0,64,1709)
    if p == 1709:
        copyw(w,840736,4096,32)
        return call(o,w,1710,3,get(w,840064),0,0,0,0,0,0)
    if p == 1710:
        return call(o,w,1711,74,get(w,840008),0,0,0,0,0,0)
    if p == 1711:
        return call(o,w,1712,5,get(w,840008),1200,0,0,0,0,12)
    if p == 1712:
        if scratch_identity(w,840256) == 0:
            return finish(o,w,65)
        copyw(w,840256,1200,144)
        return call(o,w,7,319,61000,3,0,0,0,0,3)
    return finish(o,w,65)

def scratch_transport(s:readbuf,o:mutbuf,w:mutbuf,p:u64,r:u64) -> u32:
    if failed(r):
        return finish(o,w,74)
    if p == 1750:
        fill_range(w,900000,8704,0)
        put(w,900000,@SCRATCH_DESCRIPTOR@)
        put(w,900008,1)
        put(w,900016,get(w,840016))
        copyw(w,900064,840256,144)
        copyw(w,900208,840416,144)
        copyw(w,900352,840736,32)
        copyw(w,900512,860000,get(w,840016)+1)
        return writing_at(o,w,get(w,2064),900000,8704,7340032,1751)
    if p == 1751:
        return hash_view(o,w,get(w,2064),7340032,8704,1752)
    if p == 1752:
        copyw(w,840768,4096,32)
        return resume(s,o,w,513)
    if p == 1753:
        return reading(o,w,get(w,2064),920000,8704,7340032,1754)
    if p == 1754:
        if same(w,900000,920000,8704) == 0:
            return finish(o,w,74)
        return resume(s,o,w,600)
    if p == 1760:
        if get(w,900000) != @SCRATCH_DESCRIPTOR@ or get(w,900008) != 1 or get(w,900016) < 2 or get(w,900016) > 8191 or zeros(w,900024,40) == 0 or zeros(w,900384,128) == 0:
            return finish(o,w,65)
        n = get(w,900016)
        if byte(w,900512) != 47 or path_valid(w,900513,n-1,0) == 0 or zeros(w,900512+n,8192-n) == 0:
            return finish(o,w,65)
        put(w,840016,n)
        copyw(w,860000,900512,n+1)
        copyw(w,840256,900064,144)
        copyw(w,840416,900208,144)
        copyw(w,840736,900352,32)
        return hash_view(o,w,get(w,2064),7340032,8704,1761)
    if p == 1761:
        if same(w,4096,400096,32) == 0:
            return finish(o,w,65)
        return open_path(s,o,w,860000,get(w,840016),18446744073709551516,0,1762)
    if p == 1762:
        put(w,840064,get(w,2592))
        return call(o,w,1763,5,get(w,840064),1200,0,0,0,0,12)
    if p == 1763:
        if private_directory(w) == 0 or scratch_stable(w,840256) == 0:
            return finish(o,w,65)
        return call(o,w,1764,3,get(w,840064),0,0,0,0,0,0)
    if p == 1764:
        return call(o,w,1765,5,get(w,840008),1200,0,0,0,0,12)
    if p == 1765:
        if private_directory(w) == 0 or scratch_stable(w,840256) == 0:
            return finish(o,w,65)
        return start_capture(s,o,w,61920,18,get(w,840008),64,256,840736,0,1766)
    if p == 1766:
        if same(w,18000,840416,56) == 0 or same(w,18088,840504,32) == 0:
            return finish(o,w,65)
        return call(o,w,1767,3,get(w,2320),0,0,0,0,0,0)
    if p == 1767:
        return hash_view(o,w,get(w,2064),1048576,get(w,2080),808)
    return finish(o,w,65)

def scratch_stage(s:readbuf,o:mutbuf,w:mutbuf,p:u64,r:u64) -> u32:
    if failed(r):
        return finish(o,w,74)
    if p == 1800:
        if private_directory(w) == 0 or scratch_stable(w,840256) == 0:
            return finish(o,w,65)
        stage_name(w)
        return call(o,w,1801,258,get(w,840008),350100,448,0,0,0,12)
    if p == 1801:
        return call(o,w,1802,5,get(w,840008),1200,0,0,0,0,12)
    if p == 1802:
        if scratch_identity(w,840256) == 0:
            return finish(o,w,65)
        copyw(w,840256,1200,144)
        return call(o,w,1803,257,get(w,840008),350100,720896,0,0,0,12)
    if p == 1803:
        if r < 3:
            return finish(o,w,74)
        put(w,840024,r)
        return call(o,w,1804,5,r,1200,0,0,0,0,12)
    if p == 1804:
        if private_directory(w) == 0:
            return finish(o,w,65)
        copyw(w,842000+get(w,2128)*144,1200,144)
        return call(o,w,905,257,get(w,2192),61448,655554,384,0,0,12)
    if p == 1810:
        if private_directory(w) == 0 or scratch_identity(w,842000+get(w,2128)*144) == 0:
            return finish(o,w,65)
        return scratch_scan_start(o,w,get(w,840024),2,1811)
    if p == 1811:
        return call(o,w,1812,91,get(w,840024),320,0,0,0,0,0)
    if p == 1812:
        return call(o,w,1813,74,get(w,840024),0,0,0,0,0,0)
    if p == 1813:
        return call(o,w,1814,5,get(w,840024),1200,0,0,0,0,12)
    if p == 1814:
        if getn(w,1224,4) & 65535 != 16704 or getn(w,1228,4) != get(w,2000):
            return finish(o,w,65)
        copyw(w,842000+get(w,2128)*144,1200,144)
        put(w,2400,0)
        return resume(s,o,w,1044)
    if p == 1816:
        put(w,2232,0)
        put(w,2128,get(w,2128)+1)
        return resume(s,o,w,1100)
    return finish(o,w,65)

def scratch_terminal_start(o:mutbuf,w:mutbuf,after:u64) -> u32:
    put(w,840144,after)
    return call(o,w,1820,5,get(w,840008),1200,0,0,0,0,12)

def scratch_terminal(s:readbuf,o:mutbuf,w:mutbuf,p:u64,r:u64) -> u32:
    if failed(r):
        return finish(o,w,74)
    if p == 1820:
        if private_directory(w) == 0 or scratch_stable(w,840256) == 0:
            return finish(o,w,65)
        return open_path(s,o,w,860000,get(w,840016),18446744073709551516,0,1821)
    if p == 1821:
        put(w,840064,get(w,2592))
        return call(o,w,1822,5,get(w,840064),1200,0,0,0,0,12)
    if p == 1822:
        if private_directory(w) == 0 or scratch_stable(w,840256) == 0:
            return finish(o,w,65)
        return call(o,w,1823,3,get(w,840064),0,0,0,0,0,0)
    if p == 1823:
        return start_capture(s,o,w,61920,18,get(w,840008),64,256,840736,0,1840)
    if p == 1840:
        if same(w,18000,840416,56) == 0 or same(w,18088,840504,32) == 0:
            return finish(o,w,65)
        return call(o,w,1841,3,get(w,2320),0,0,0,0,0,0)
    if p == 1841:
        return scratch_scan_start(o,w,get(w,840008),1,1824)
    if p == 1824:
        put(w,840128,0)
        return resume(s,o,w,1825)
    if p == 1825:
        index = get(w,840128)
        if index == get(w,2136):
            return call(o,w,1829,5,get(w,840008),1200,0,0,0,0,12)
        store(w,350100,115)
        n = decimal_text(w,350101,index)
        store(w,350101+n,0)
        return open_path(s,o,w,350100,n+1,get(w,840008),0,1826)
    if p == 1826:
        put(w,840064,get(w,2592))
        return call(o,w,1827,5,get(w,840064),1200,0,0,0,0,12)
    if p == 1827:
        if scratch_stable(w,842000+get(w,840128)*144) == 0:
            return finish(o,w,65)
        return call(o,w,1828,3,get(w,840064),0,0,0,0,0,0)
    if p == 1828:
        put(w,840128,get(w,840128)+1)
        return resume(s,o,w,1825)
    if p == 1829:
        if private_directory(w) == 0 or scratch_stable(w,840256) == 0:
            return finish(o,w,65)
        return resume(s,o,w,get(w,840144))
    return finish(o,w,65)

def scratch_receipt(s:readbuf,o:mutbuf,w:mutbuf,p:u64,r:u64) -> u32:
    if failed(r):
        return finish(o,w,74)
    if p == 1830:
        return call(o,w,1831,5,get(w,2056),1200,0,0,0,0,12)
    if p == 1831:
        if private_directory(w) == 0:
            return finish(o,w,65)
        n = 640+get(w,2136)*144+get(w,840016)+1
        if n > 18048:
            return finish(o,w,65)
        put(w,840152,n)
        fill_range(w,900000,n,0)
        put(w,900000,@SCRATCH_RECEIPT@)
        put(w,900008,1)
        put(w,900016,n)
        put(w,900024,get(w,2136))
        put(w,900032,get(w,2096))
        put(w,900040,get(w,840016))
        put(w,900048,180)
        put(w,900056,3000000000)
        copyw(w,900064,21000,32)
        copyw(w,900096,21032,32)
        copyw(w,900128,840256,144)
        copyw(w,900272,1200,144)
        copyw(w,900416,840736,32)
        build_receipt(w,0)
        copyw(w,900512,390000,128)
        copyw(w,900640,842000,get(w,2136)*144)
        copyw(w,900640+get(w,2136)*144,860000,get(w,840016)+1)
        return call(o,w,1832,257,get(w,2056),61952,655554,384,0,0,12)
    if p == 1832:
        if r < 3:
            return finish(o,w,74)
        put(w,840064,r)
        return writing(o,w,r,900000,get(w,840152),1833)
    if p == 1833:
        return call(o,w,1834,91,get(w,840064),256,0,0,0,0,0)
    if p == 1834:
        return call(o,w,1835,74,get(w,840064),0,0,0,0,0,0)
    if p == 1835:
        return reading(o,w,get(w,840064),920000,get(w,840152),0,1836)
    if p == 1836:
        if same(w,900000,920000,get(w,840152)) == 0:
            return finish(o,w,74)
        return call(o,w,1837,3,get(w,840064),0,0,0,0,0,0)
    if p == 1837:
        return call(o,w,1838,74,get(w,2056),0,0,0,0,0,0)
    if p == 1838:
        build_receipt(w,1)
        put(w,3024,0)
        return call(o,w,1490,1,1,390000,128,0,0,0,12)
    if p == 1850:
        if get(w,2312) != 640+get(w,2136)*144+get(w,840016)+1 or getn(w,18024,4) & 4095 != 256 or getn(w,18028,4) != get(w,2000):
            return finish(o,w,65)
        put(w,840152,get(w,2312))
        return reading(o,w,get(w,2320),900000,get(w,2312),0,1851)
    if p == 1851:
        if get(w,900000) != @SCRATCH_RECEIPT@ or get(w,900008) != 1 or get(w,900016) != get(w,840152) or get(w,900024) != get(w,2136) or get(w,900032) != get(w,2096) or get(w,900040) != get(w,840016) or get(w,900048) != 180 or get(w,900056) != 3000000000:
            return finish(o,w,65)
        if same(w,900064,21000,32) == 0 or same(w,900096,21032,32) == 0 or same(w,900416,840736,32) == 0 or zeros(w,900448,64) == 0:
            return finish(o,w,65)
        if same(w,900128,840256,16) == 0 or same(w,900152,840280,16) == 0 or same(w,900640+get(w,2136)*144,860000,get(w,840016)+1) == 0:
            return finish(o,w,65)
        build_receipt(w,0)
        if same(w,900512,390000,128) == 0:
            return finish(o,w,65)
        copyw(w,840256,900128,144)
        copyw(w,842000,900640,get(w,2136)*144)
        return call(o,w,1852,3,get(w,2320),0,0,0,0,0,0)
    if p == 1852:
        return call(o,w,1853,5,get(w,2056),1200,0,0,0,0,12)
    if p == 1853:
        if private_directory(w) == 0 or scratch_identity(w,900272) == 0:
            return finish(o,w,65)
        return scratch_terminal_start(o,w,1854)
    if p == 1854:
        return resume(s,o,w,1500)
    return finish(o,w,65)
'''


def extend(text):
    """Add one explicit capability while retaining every original default arm."""
    text = _change(text, "advance",
                   "    p = get(w,0)\n    r = get(w,8)",
                   "    p = get(w,0)\n    r = get(w,8)\n"
                   "    if p >= 1700 and p < 2000:\n"
                   "        return construction_scratch(s,o,w,p,r)")
    text = _change(text, "arguments", "if argc != 7 and argc != 4:",
                   "if argc != 7 and argc != 9 and argc != 4 and argc != 5:")
    text = _change(text, "arguments", "put(w,2016,choose(argc == 4,1,0))",
                   "put(w,2016,choose(argc == 4 or argc == 5,1,0))\n"
                   "    put(w,840000,choose(argc == 9 or argc == 5,1,0))")
    text = _change(text, "arguments", "if argc == 4:", "if argc == 4 or argc == 5:")
    text = _change(text, "arguments", "put(w,choose(i == 2,2064,2056),fd)",
                   "put(w,choose(i == 2,2064,choose(i == 3,2056,840008)),fd)")
    text = _change(text, "arguments",
                   "size = choose(index == 1,11,8)\n"
                   "                if n != size or same_input(s,w,at+8,62000+index*16,size) == 0:",
                   "size = choose(index == 3,22,choose(index == 1,11,8))\n"
                   "                flag = choose(index == 3,62064,62000+index*16)\n"
                   "                if n != size or same_input(s,w,at+8,flag,size) == 0:")
    text = _change(text, "arguments",
                   "copy_input(s,w,320000+index*8192,at+8,n+1)\n"
                   "                put(w,2800+index*8,n)",
                   "target = choose(index == 3,860000,320000+index*8192)\n"
                   "                copy_input(s,w,target,at+8,n+1)\n"
                   "                put(w,choose(index == 3,840016,2800+index*8),n)")
    text = _change(text, "arguments", "    return 1",
                   "    if argc == 9:\n"
                   "        if path_valid(w,860001,get(w,840016)-1,0) == 0:\n"
                   "            return 0\n"
                   "        i = 0\n"
                   "        while i < 3:\n"
                   "            if scratch_overlap(w,860000,get(w,840016),320000+i*8192,get(w,2800+i*8)) != 0:\n"
                   "                return 0\n"
                   "            i = i+1\n"
                   "    return 1")
    text = _change(text, "startup",
                   "if get(w,2064) == get(w,2056):",
                   "if get(w,2064) == get(w,2056) or (get(w,840000) != 0 and (get(w,840008) == get(w,2064) or get(w,840008) == get(w,2056))):")
    text = _change(text, "startup",
                   "        return call(o,w,7,319,61000,3,0,0,0,0,3)",
                   "        if get(w,840000) != 0:\n"
                   "            return open_path(s,o,w,860000,get(w,840016),18446744073709551516,0,1700)\n"
                   "        return call(o,w,7,319,61000,3,0,0,0,0,3)")
    text = _change(text, "reserved_output", "    return 0",
                   "    if get(w,840000) != 0 and n == 28 and same(w,at,61952,28) != 0:\n"
                   "        return 1\n"
                   "    return 0")
    text = _change(text, "capture_all",
                   "return writing_at(o,w,get(w,2064),6291456,(get(w,2096)+8)*128,8192,513)",
                   "return writing_at(o,w,get(w,2064),6291456,(get(w,2096)+8)*128,8192,choose(get(w,840000) != 0,1750,513))")
    text = _change(text, "capture_all", "put(w,400008,1)",
                   "put(w,400008,choose(get(w,840000) != 0,2,1))")
    text = _change(text, "capture_all",
                   "put(w,400064,get(w,2000))\n        return writing(",
                   "put(w,400064,get(w,2000))\n"
                   "        if get(w,840000) != 0:\n"
                   "            put(w,400072,1)\n"
                   "            put(w,400080,8704)\n"
                   "            put(w,400088,7340032)\n"
                   "            copyw(w,400096,840768,32)\n"
                   "        return writing(")
    text = _change(text, "capture_all",
                   "            return resume(s,o,w,600)",
                   "            return resume(s,o,w,choose(get(w,840000) != 0,1753,600))")
    text = _change(text, "owner_request", "put(w,400088,4)",
                   "put(w,400088,choose(get(w,840000) != 0,5,4))")
    text = _change(text, "owner_request", "put(w,400104,2)",
                   "put(w,400104,choose(get(w,840000) != 0,3,2))")
    text = _change(text, "owner_request",
                   "    at = argument(w,at,351000,n)\n    at = argument(w,at,61200,5)",
                   "    at = argument(w,at,351000,n)\n"
                   "    if get(w,840000) != 0:\n"
                   "        n = decimal_text(w,351000,get(w,840008))\n"
                   "        at = argument(w,at,351000,n)\n"
                   "    at = argument(w,at,61200,5)")
    text = _change(text, "owner_request",
                   "    put(w,at+8,get(w,2856))\n    return at+16-400000",
                   "    put(w,at+8,get(w,2856))\n"
                   "    if get(w,840000) != 0:\n"
                   "        put(w,at+16,get(w,840008))\n"
                   "        return at+24-400000\n"
                   "    return at+16-400000")
    text = _change(text, "outer_owner",
                   "        return launch(o,w,get(w,16048),get(w,2280),0,8,614)",
                   "        if get(w,840000) != 0:\n"
                   "            put(w,540064,get(w,840008))\n"
                   "        return launch(o,w,get(w,16048),get(w,2280),0,choose(get(w,840000) != 0,9,8),614)")
    text = _change(text, "inner_start", "get(w,400008) != 1",
                   "get(w,400008) != choose(get(w,840000) != 0,2,1)")
    text = _change(text, "inner_start", "zeros(w,400072,56) == 0",
                   "choose(get(w,840000) != 0,1,zeros(w,400072,56)) == 0")
    text = _change(text, "inner_start",
                   "        put(w,2080,get(w,400032))",
                   "        if get(w,840000) != 0 and (get(w,400072) != 1 or get(w,400080) != 8704 or get(w,400088) != 7340032 or nonzero_pin(w,400096) == 0):\n"
                   "            return finish(o,w,65)\n"
                   "        put(w,2080,get(w,400032))")
    text = _change(text, "inner_start",
                   "        return hash_view(o,w,get(w,2064),1048576,get(w,2080),808)",
                   "        if get(w,840000) != 0:\n"
                   "            return reading(o,w,get(w,2064),900000,8704,7340032,1760)\n"
                   "        return hash_view(o,w,get(w,2064),1048576,get(w,2080),808)")
    text = _change(text, "driver_frame", "put(w,200024,get(w,2192))",
                   "put(w,200024,choose(get(w,840000) != 0,get(w,840024),get(w,2192)))")
    text = _change(text, "run_stage",
                   "        return call(o,w,905,257,get(w,2192),61448,655554,384,0,0,12)",
                   "        if get(w,840000) != 0:\n"
                   "            return call(o,w,1800,5,get(w,840008),1200,0,0,0,0,12)\n"
                   "        return call(o,w,905,257,get(w,2192),61448,655554,384,0,0,12)")
    text = _change(text, "run_stage", "put(w,540000+n*8,get(w,2192))",
                   "put(w,540000+n*8,choose(get(w,840000) != 0,get(w,840024),get(w,2192)))")
    text = _change(text, "publication",
                   "return start_capture(s,o,w,pub+64,get(w,pub),get(w,2192),",
                   "return start_capture(s,o,w,pub+64,get(w,pub),choose(get(w,840000) != 0,get(w,840024),get(w,2192)),")
    text = _change(text, "publication",
                   "return call(o,w,1021,263,get(w,2192),pub+64,0,0,0,0,12)",
                   "return call(o,w,1021,263,choose(get(w,840000) != 0,get(w,840024),get(w,2192)),pub+64,0,0,0,0,12)")
    text = _change(text, "publication", "    if p == 1043:\n        put(w,2400,0)",
                   "    if p == 1043:\n"
                   "        if get(w,840000) != 0:\n"
                   "            return call(o,w,1810,5,get(w,840024),1200,0,0,0,0,12)\n"
                   "        put(w,2400,0)")
    text = _change(text, "publication", "    if p == 1049:\n        put(w,2232,0)",
                   "    if p == 1049:\n"
                   "        if get(w,840000) != 0:\n"
                   "            return call(o,w,1816,3,get(w,2192),0,0,0,0,0,0)\n"
                   "        put(w,2232,0)")
    text = _change(text, "inner_complete", "    if p == 1405:\n        build_receipt(w,1)",
                   "    if p == 1405:\n"
                   "        if get(w,840000) != 0:\n"
                   "            return scratch_terminal_start(o,w,1830)\n"
                   "        build_receipt(w,1)")
    text = _change(text, "postverify",
                   "            return resume(s,o,w,1500)",
                   "            if get(w,840000) != 0:\n"
                   "                return start_capture(s,o,w,61952,28,get(w,2056),18048,256,0,0,1850)\n"
                   "            return resume(s,o,w,1500)")
    native = NATIVE
    for key, raw in (("SCRATCH_CLAIM", b"HIACSC01"),
                     ("SCRATCH_DESCRIPTOR", b"HIACSD01"),
                     ("SCRATCH_RECEIPT", b"HIACSR01")):
        native = native.replace("@" + key + "@", str(int.from_bytes(raw, "little")))
    return text + "\n" + native


def constants():
    return [(61920, CLAIM_NAME + b"\0"),
            (61952, RECEIPT_NAME + b"\0"),
            (62064, b"--construction-scratch\0")]


def modules(text):
    """Split effects at the existing return-4 phase boundary, with no new host.

    The entry carrier invokes the second, source-derived policy only after the
    primary policy returns 5. The secondary policy accepts only phase zero
    (the unchanged argv/initialization operation) or its explicit 1700..1999
    capability phases. It returns the original syscall/relocation/SHA/continue
    effects; every common continuation returns through the primary policy.
    No function/block/instruction or capsule capacity is enlarged.
    """
    nodes = ast.parse(text).body
    definitions = {node.name: node for node in nodes}
    startup = definitions["startup"]
    initial = startup.body[0]
    if (not isinstance(initial, ast.If)
            or ast.unparse(initial.test) != "p == 0"):
        raise ValueError("scratch module requires original initial admission")
    main_nodes = [ast.parse(ast.unparse(node)).body[0] for node in nodes]
    for node in main_nodes:
        if node.name == "startup":
            del node.body[0]
        elif node.name == "advance":
            guard = node.body[3]
            if not isinstance(guard, ast.If) or "construction_scratch" not in ast.unparse(guard):
                raise ValueError("scratch module dispatch predecessor differs")
            guard.test = ast.parse("p == 0 or (p >= 1700 and p < 2000)", mode="eval").body
            guard.body = [ast.Return(ast.Constant(5))]
    secondary = ast.parse("""def advance(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) != 65536 or length(o) != 128 or length(w) != 8388608:
        return 0
    p = get(w,0)
    r = get(w,8)
    if p == 0:
        return 0
    if p >= 1700 and p < 2000:
        return construction_scratch(s,o,w,p,r)
    return finish(o,w,65)
""").body[0]
    secondary.body[3].body = initial.body

    def reachable(all_nodes):
        by_name = {node.name: node for node in all_nodes}
        selected = {"advance"}
        queue = ["advance"]
        while queue:
            name = queue.pop()
            for call in ast.walk(by_name[name]):
                if isinstance(call, ast.Call) and isinstance(call.func, ast.Name):
                    target = call.func.id
                    if target in by_name and target not in selected:
                        selected.add(target)
                        queue.append(target)
        ordered = [by_name["advance"], *[node for node in all_nodes
                   if node.name != "advance" and node.name in selected]]
        return "\n\n".join(ast.unparse(node) for node in ordered) + "\n"

    return (reachable(main_nodes),
            reachable([secondary, *[node for node in nodes if node.name != "advance"]]))

