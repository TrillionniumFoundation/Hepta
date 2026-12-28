"""HIA memory-only service controller and isolated metadata projection entry."""
import ast
from pathlib import Path
import re
from tools.generate_hia_mcp_service import document
from hepta.hia_agent_assembly import render_assembly
from packet import need, pin

ROLES = {
    1:"mcp_service_stream",
    2:"mcp_sdk_request",
    3:"mcp_service_session",
    4:"mcp_service_dispatch",
    5:"mcp_service_response",
    6:"mcp_service_reply",
    7:"mcp_canonical",
    8:"mcp_service_json",
    9:"mcp_catalog_wire",
    10:"mcp_request_audit_history",
    11:"projection",
}
M = 1 << 20
STATE = 384*M
PLAN = STATE
MEM = STATE+4096
AUDIT = 288*M
TRACE = 32768
AT = dict(STATE=STATE, PLAN=PLAN, MEMORY=MEM, AUDIT=AUDIT, TRACE=TRACE,
          CACHE=3*M, REQUEST=32*M, READ_CHUNK=94*M, SESSION_OUT=48*M,
          SESSION_PHASE=66*M+27263040, PURE_INPUT=96*M, PURE_OUTPUT=112*M, PURE_WORK=128*M,
          CATALOG_RAW=264*M, CATALOG_RESULT=265*M, HISTORY_REPLY=369*M,
          S_CATALOG_RESULT=32768+9*16, S_HISTORY_AFTER=32768+35*16,
          A_INPUT=AUDIT+262144, HOT=AUDIT+M, QUERY=AUDIT+16*M,
          TICKETS=AUDIT+7*M, W_CANONICAL=64+262144*56+8*M+16384)

# The application test buffer carries four 256-byte metadata records, an
# owner selector, the original catalog then a batch of newline-delimited requests.
SOURCE = r'''
def control(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 1120 or length(w) != MEMORY or length(o) != 1048576:
        return 0
    if get(o, 64) == 11936128518282651045:
        catalog = word_load(s, 0)
        size = word_load(s, 8)
        if catalog == 0 or catalog > 800000 or size == 0 or size > 65536 or 1120 + catalog + size != length(s):
            return 0
        fill_range(o, 0, TRACE, 0)
        put(o, 72, TRACE)
        put(w, 64, CACHE)
        put(w, 176, CACHE)
        put(w, 200, 0)
        put(w, 216, 0)
        copy_in(s, w, 1120, CATALOG_RAW, catalog)
        copy_in(s, w, 1120 + catalog, READ_CHUNK, size)
        copy_in(s, w, 32, A_INPUT + 128, 64)
        copy_in(s, w, 96, HOT, 1024)
        put(w, AUDIT + 200, 4)
        put(w, TICKETS, 1)
        cp(w, HOT + 512, TICKETS + 64, 64)
        return request(o, 9, CATALOG_RAW, catalog, PURE_OUTPUT, 8389120, PURE_WORK, 33554432)
    if get(o, 64) >= 496:
        return 0
    role = get(o, 0)
    result = get(o, 8)
    pos = 256 + get(o, 64) * 64
    put(o, pos, role)
    put(o, pos + 8, result)
    put(o, pos + 16, get(w, 16))
    put(o, pos + 24, get(w, 0))
    put(o, pos + 32, get(w, SESSION_PHASE))
    put(o, pos + 40, get(w, 264))
    put(o, pos + 48, get(w, 2176))
    put(o, pos + 56, get(o, 72))
    put(o, 64, get(o, 64) + 1)
    if role == 9:
        if result < 2 or result > 1048576:
            return 0
        put(o, 80, 1)
        return request(o, 7, PURE_OUTPUT, result, PURE_INPUT, 8388608, PURE_WORK, W_CANONICAL)
    if role == 7 and get(o, 80) == 1:
        if result < 2 or result > 1048576:
            return 0
        put(o, 80, 2)
        cp(w, PURE_INPUT, CATALOG_RESULT, result)
        put(w, S_CATALOG_RESULT, CATALOG_RESULT)
        put(w, S_CATALOG_RESULT + 8, result)
        put(w, 0, 1)
        put(w, 8, word_load(s, 8))
        put(w, 16, 2)
        return owner(o, 1)
    if role == 10 or role == 11:
        if result != 6 or get(w, AUDIT + 16) != 12:
            return 0
        n = get(w, AUDIT + 400)
        if get(w, AUDIT + 96) != 0:
            put(w, 2016, 1)
        else:
            if n < 66 or n > 65600:
                return 0
            cp(w, QUERY + 64, HISTORY_REPLY + 64, n - 64)
            put(w, 2200, n)
            put(w, 2184, 0)
            put(w, 2016, 0)
        put(w, 16, 3)
        put(w, 0, 32)
        put(w, 8, 0)
        return owner(o, 4)
    if role != 1 and role != 4 and role != 5:
        put(w, 8, result)
        return resume(o, w)
    if result == 6:
        return resume(o, w)
    if result == 5:
        code = get(w, PLAN)
        task = 0
        if code == 9:
            task = 2
        elif code == 0:
            task = 3
        elif code == 2:
            task = 7
        elif code == 1:
            task = 6
        else:
            return 0
        return request(o, task, get(w, PLAN + 8), get(w, PLAN + 16), get(w, PLAN + 24), get(w, PLAN + 32), get(w, PLAN + 40), get(w, PLAN + 48))
    if result == 4:
        return request(o, 8, get(w, PLAN), get(w, PLAN + 8), get(w, PLAN + 16), get(w, PLAN + 24), get(w, PLAN + 32), get(w, PLAN + 40))
    if result == 1 and role == 1 and get(w, PLAN) == 1 and get(w, PLAN + 8) == 1:
        start = get(w, PLAN + 16)
        count = get(w, PLAN + 24)
        cursor = get(o, 72)
        if count == 0 or count > 850000 or start < SESSION_OUT or start + count > SESSION_OUT + 16777728 or cursor + count > 1048576:
            return 0
        if count > 256 and get(w, 248) == 0:
            count = 127
        send(w, o, start, cursor, count)
        put(o, 72, cursor + count)
        put(w, 8, count)
        return owner(o, 1)
    return 0

def resume(o:mutbuf, w:mutbuf) -> u32:
    module = get(w, 16)
    phase = get(w, 0)
    if module == 2:
        return owner(o, 1)
    if module == 3:
        return owner(o, 4)
    if module == 5:
        return owner(o, 5)
    if module == 6 and phase == 100:
        if get(w, 200) != 0 or get(w, 216) != get(w, 208):
            return 0
        return finish_result(get(o, 72))
    if module == 6 and phase == 0:
        tool = get(w, SESSION_OUT + 32)
        if get(w, SESSION_OUT + 8) != 2 or tool < 13 or tool > 15:
            return 0
        put(w, 16, 3)
        put(w, 0, 0)
        return owner(o, 4)
    if module == 9 and phase == 0:
        op = get(w, 1920)
        if op < 3 or op > 5 or get(w, 1992) != 3 or get(w, 2000) != 32:
            return 0
        limit = get(w, 2176)
        after = get(w, S_HISTORY_AFTER + 8)
        if limit > 32 or (after != 0 and after != 64):
            return 0
        put(w, A_INPUT + 88, limit)
        put(w, A_INPUT + 96, after)
        if after != 0:
            cp(w, get(w, S_HISTORY_AFTER), A_INPUT + 192, after)
        put(w, AUDIT, 1)
        put(w, AUDIT + 16, choose(op == 3, 15, 16))
        put(w, AUDIT + 48, 0)
        put(w, AUDIT + 96, 0)
        put(w, AUDIT + 312, op)
        put(w, AUDIT + 400, 0)
        return request(o, choose(op == 3, 10, 11), 0, 0, PLAN, 128, AUDIT, 33554432)
    return 0

def finish_result(n:u64) -> u32:
    return n

def owner(o:mutbuf, role:u64) -> u32:
    return request(o, role, 0, 0, PLAN, 128, 0, STATE)

def request(o:mutbuf, role:u64, a:u64, b:u64, c:u64, d:u64, e:u64, f:u64) -> u32:
    put(o, 0, role)
    put(o, 16, a)
    put(o, 24, b)
    put(o, 32, c)
    put(o, 40, d)
    put(o, 48, e)
    put(o, 56, f)
    return 1

def get(w:mutbuf, pos:u64) -> u64:
    return word_load(w, pos)

def put(w:mutbuf, pos:u64, n:u64) -> u64:
    word_store(w, pos, n)
    return 0

def cp(w:mutbuf, start:u64, target:u64, n:u64) -> u64:
    i = 0
    while i + 8 <= n:
        put(w, target + i, get(w, start + i))
        i = i + 8
    while i < n:
        store(w, target + i, byte(w, start + i))
        i = i + 1
    return n

def send(w:mutbuf, o:mutbuf, start:u64, target:u64, n:u64) -> u64:
    i = 0
    while i + 8 <= n:
        put(o, target + i, get(w, start + i))
        i = i + 8
    while i < n:
        store(o, target + i, byte(w, start + i))
        i = i + 1
    return n

def copy_in(s:readbuf, w:mutbuf, start:u64, target:u64, n:u64) -> u64:
    i = 0
    while i + 8 <= n:
        put(w, target + i, word_load(s, start + i))
        i = i + 8
    while i < n:
        store(w, target + i, byte(s, start + i))
        i = i + 1
    return n
'''


def source():
    raw = re.sub(r"\b[A-Z][A-Z0-9_]*\b", lambda m:str(AT[m[0]]), SOURCE)
    return render_assembly(document(raw, "service_memory_control")).encode()

# Enter only the pure, already loaded record projections. Keep every
# checked-in non-entry function in its original numbered position.
PROJECTION = r'''
def advance(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) != 33554432 or length(s) != 0 or get(w, 200) > 4 or get(w, 262240) != 0:
        return 0
    if get(w, 312) != 4 and get(w, 312) != 5:
        return 0
    fill_range(w, 24117248, 262144, 0)
    if get(w, 312) == 5:
        usage_prepare(w)
    index = 0
    while index < get(w, 200):
        copy_state(w, 1048576 + index * 256, 17842432, 256)
        if select_record(w) == False:
            return 0
        index = index + 1
    if render_page(w) == False:
        return 0
    put(w, 16, 12)
    put(w, 0, 0)
    return 6
'''


def projection(original):
    from tools.generate_hia_mcp_request_audit_archive_query import source as author
    raw = author()
    nodes = ast.parse(raw).body
    need(nodes[0].name == "advance", "archive entry")
    changed = PROJECTION+raw[raw.index("\ndef "+nodes[1].name+"("):]
    result = render_assembly(document(changed, "memory_metadata_projection")).encode()
    need(result[result.index(b"fn f1("):] == original[original.index(b"fn f1("):], "all projection helpers")
    return result
