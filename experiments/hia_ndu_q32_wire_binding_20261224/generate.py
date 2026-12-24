"""Deterministic authoring of bounded original NDU wire semantic HIA binder.

Only authoring uses Python AST. Generated canonical HIA executes all arena
field matching, integer parsing, semantic checks and typed output copies.
"""
from pathlib import Path
import argparse,ast,sys
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
FIELDS=("schema","objective_digest","snapshot_digest","generation","utility_unit","resource_unit","risk_unit","resource_budget_q32","risk_ceiling_q32","candidates",
        "id","verified","verification_digest","support_digest","resource_cost_q32","risk_q32","uncertainty_q32","terminal_q32","events",
        "event_digest","preference_digest","instant_q32","discount_q32")
SYMBOLS=FIELDS+("hepta.hia.ndu.request.v1","probability","nanoseconds","microseconds","bytes","modeled-work","abstain")
CODES={x:i+1 for i,x in enumerate(SYMBOLS)}
ERR=4294967000
M=(1<<64)-1

def literals():
    out=["def literal(a:readbuf, at:u64, size:u64, code:u64) -> u64:"]
    for text,code in CODES.items():
        b=text.encode("ascii")
        out.append(f"    if code == {code}:")
        out.extend([f"        if size != {len(b)}:","            return 0"])
        for i in range(0,len(b),8):
            chunk=b[i:i+8]
            if len(chunk)==8:
                out.extend([f"        if load_word(a, at + {i}) != {int.from_bytes(chunk,'little')}:","            return 0"])
            else:
                for k,c in enumerate(chunk,i):out.extend([f"        if byte(a, at + {k}) != {c}:","            return 0"])
        out.append("        return 1")
    out.append("    return 0");return "\n".join(out)
def structure_function(name,fields):
    out=[f"def {name}(s:readbuf, a:readbuf, record:u64) -> u64:",
         f"    if load_word(a, record) != 6 or load_word(a, record + 32) != {len(fields)}:","        return 0"]
    for key,kind in fields:
        out.extend([f"    x = member(a, record, {CODES[key]})","    if x == 0:","        return 0"])
        if kind=="bool":out.extend(["    if load_word(a, x) != 1 and load_word(a, x) != 2:","        return 0"])
        elif kind in ("i64","u64"):
            mode=1 if kind=="i64" else 0
            out.extend([f"    if integer_ok(s, a, x, {mode}) == 0:","        return 0"])
        else:out.extend([f"    if load_word(a, x) != {kind}:","        return 0"])
    out.append("    return 1");return "\n".join(out)
def source():
    s=[literals(),r'''
def node_offset(index:u64) -> u64:
    return 64 + index * 56

def arena_ok(s:readbuf, a:readbuf) -> u64:
    if length(s) > 131072 or length(a) < 64 or length(a) > 1048576:
        return 0
    if load_word(a, 0) != 5208772604367785521:
        return 0
    n = load_word(a, 8)
    base = load_word(a, 16)
    end = load_word(a, 24)
    if n < 1 or n > 8192 or base != 64 + n * 56:
        return 0
    if end != length(a) or end != load_word(a, 32) or base > end:
        return 0
    if load_word(a, 40) != length(s) or load_word(a, 48) != 1 or load_word(a, 56) != 0:
        return 0
    if load_word(a, 72) != 18446744073709551615 or load_word(a, 80) != 18446744073709551615:
        return 0
    i = 0
    edges = 0
    while i < n:
        r = node_offset(i)
        kind = load_word(a, r)
        parent = load_word(a, r + 8)
        sibling = load_word(a, r + 16)
        at = load_word(a, r + 24)
        size = load_word(a, r + 32)
        key = load_word(a, r + 40)
        keysize = load_word(a, r + 48)
        if kind > 6:
            return 0
        if i != 0 and parent >= i:
            return 0
        if sibling != 18446744073709551615 and (sibling <= i or sibling >= n):
            return 0
        if kind == 5 or kind == 6:
            if size > n:
                return 0
            child = at
            j = 0
            while j < size:
                if child <= i or child >= n:
                    return 0
                cr = node_offset(child)
                if load_word(a, cr + 8) != i:
                    return 0
                next_child = load_word(a, cr + 16)
                if next_child != 18446744073709551615 and (next_child <= child or next_child >= n):
                    return 0
                child = next_child
                j = j + 1
            if child != 18446744073709551615:
                return 0
            edges = edges + size
            if edges >= n:
                return 0
        if kind == 4:
            if at < base or at > end or size > end - at:
                return 0
        if kind == 3:
            if at > length(s) or size < 1 or size > length(s) - at:
                return 0
        object_parent = False
        if i != 0:
            object_parent = load_word(a, node_offset(parent)) == 6
        if object_parent:
            if key < base or key > end or keysize > end - key:
                return 0
        else:
            if key != 0 or keysize != 0:
                return 0
        i = i + 1
    if edges != n - 1:
        return 0
    return 1

def member(a:readbuf, record:u64, code:u64) -> u64:
    item = load_word(a, record + 24)
    while item != 18446744073709551615:
        r = node_offset(item)
        if literal(a, load_word(a, r + 40), load_word(a, r + 48), code) == 1:
            return r
        item = load_word(a, r + 16)
    return 0

def array_item(a:readbuf, record:u64, index:u64) -> u64:
    if index >= load_word(a, record + 32):
        return 0
    item = load_word(a, record + 24)
    i = 0
    while i < index:
        item = load_word(a, node_offset(item) + 16)
        i = i + 1
    return node_offset(item)

def integer_ok(s:readbuf, a:readbuf, record:u64, signed:u64) -> u64:
    if load_word(a, record) != 3:
        return 0
    at = load_word(a, record + 24)
    n = load_word(a, record + 32)
    if n < 1 or n > 20:
        return 0
    end = at + n
    negative = byte(s, at) == 45
    limit = 1844674407370955161
    tail = 5
    if signed == 1:
        limit = 922337203685477580
        tail = choose(negative, 8, 7)
    if negative:
        if signed == 0 or n < 2:
            return 0
        at = at + 1
        if byte(s, at) == 48:
            return 0
    if end - at > 1 and byte(s, at) == 48:
        return 0
    acc = 0
    while at < end:
        c = byte(s, at)
        if c < 48 or c > 57:
            return 0
        digit = c - 48
        if acc > limit or (acc == limit and digit > tail):
            return 0
        acc = acc * 10 + digit
        at = at + 1
    return 1

def integer(s:readbuf, a:readbuf, record:u64) -> u64:
    at = load_word(a, record + 24)
    end = at + load_word(a, record + 32)
    negative = byte(s, at) == 45
    if negative:
        at = at + 1
    acc = 0
    while at < end:
        acc = acc * 10 + byte(s, at) - 48
        at = at + 1
    return choose(negative, 0 - acc, acc)

def string_eq(a:readbuf, record:u64, code:u64) -> u64:
    return literal(a, load_word(a, record + 24), load_word(a, record + 32), code)

def same_string(a:readbuf, left:u64, right:u64) -> u64:
    n = load_word(a, left + 32)
    if n != load_word(a, right + 32):
        return 0
    p = load_word(a, left + 24)
    q = load_word(a, right + 24)
    i = 0
    while i < n:
        if byte(a, p + i) != byte(a, q + i):
            return 0
        i = i + 1
    return 1

def stable(a:readbuf, record:u64) -> u64:
    n = load_word(a, record + 32)
    if n < 1 or n > 128:
        return 0
    p = load_word(a, record + 24)
    i = 0
    while i < n:
        c = byte(a, p + i)
        if (c < 48 or c > 57) and (c < 65 or c > 90) and (c < 97 or c > 122) and c != 46 and c != 95 and c != 45 and c != 58:
            return 0
        i = i + 1
    return 1

def hex_digit(c:u64) -> u64:
    if c >= 48 and c <= 57:
        return c - 48
    if c >= 97 and c <= 102:
        return c - 87
    return 16

def digest_ok(a:readbuf, record:u64) -> u64:
    if load_word(a, record + 32) != 64:
        return 0
    p = load_word(a, record + 24)
    i = 0
    combined = 0
    while i < 64:
        c = hex_digit(byte(a, p + i))
        if c > 15:
            return 0
        combined = combined | c
        i = i + 1
    if combined == 0:
        return 0
    return 1

def store_digest(a:readbuf, o:mutbuf, record:u64, out:u64) -> u64:
    p = load_word(a, record + 24)
    i = 0
    while i < 32:
        value = (hex_digit(byte(a, p + 2 * i)) << 4) | hex_digit(byte(a, p + 2 * i + 1))
        store(o, out + i, value)
        i = i + 1
    return 0

def store_id(a:readbuf, o:mutbuf, record:u64, out:u64) -> u64:
    n = load_word(a, record + 32)
    p = load_word(a, record + 24)
    store_word(o, out, n)
    i = 0
    while i < 128:
        v = 0
        if i < n:
            v = byte(a, p + i)
        store(o, out + 8 + i, v)
        i = i + 1
    return 0
''',
structure_function("request_shape",[(k,t) for k,t in zip(FIELDS[:10],(4,4,4,"u64",4,4,4,"i64","i64",5))]),
structure_function("candidate_shape",[(k,t) for k,t in zip(FIELDS[10:19],(4,"bool",4,4,"i64","i64","i64","i64",5))]),
structure_function("event_shape",[(k,t) for k,t in zip(FIELDS[19:23],(4,4,"i64","i64"))]),
r'''
def shape_check(s:readbuf, a:readbuf) -> u64:
    if arena_ok(s, a) == 0:
        return ERR_ARENA
    if request_shape(s, a, 64) == 0:
        return ERR_SHAPE
    candidates = member(a, 64, K_candidates)
    item = load_word(a, candidates + 24)
    while item != 18446744073709551615:
        record = node_offset(item)
        if candidate_shape(s, a, record) == 0:
            return ERR_SHAPE
        events = member(a, record, K_events)
        event = load_word(a, events + 24)
        while event != 18446744073709551615:
            er = node_offset(event)
            if event_shape(s, a, er) == 0:
                return ERR_SHAPE
            event = load_word(a, er + 16)
        item = load_word(a, record + 16)
    return 0

def wire_shape(s:readbuf, a:readbuf) -> u32:
    return shape_check(s, a)

def header_project(s:readbuf, a:readbuf, o:mutbuf) -> u32:
    check = shape_check(s, a)
    if check != 0:
        return check
    candidates = member(a, 64, K_candidates)
    n = load_word(a, candidates + 32)
    if string_eq(a, member(a, 64, K_schema), K_SCHEMA) == 0 or n < 1 or n > 128:
        return ERR_SCHEMA
    cap = integer(s, a, member(a, 64, K_risk_ceiling_q32))
    budget = integer(s, a, member(a, 64, K_resource_budget_q32))
    ru = member(a, 64, K_resource_unit)
    resource = 4
    if string_eq(a, ru, K_NANO) == 1:
        resource = 0
    if string_eq(a, ru, K_MICRO) == 1:
        resource = 1
    if string_eq(a, ru, K_BYTES) == 1:
        resource = 2
    if string_eq(a, ru, K_WORK) == 1:
        resource = 3
    if cap > 4294967296 or budget > 9223372036854775807 or resource == 4 or string_eq(a, member(a, 64, K_risk_unit), K_PROB) == 0:
        return ERR_UNITS
    utility = member(a, 64, K_utility_unit)
    if stable(a, utility) == 0:
        return ERR_ID
    objective = member(a, 64, K_objective_digest)
    snapshot = member(a, 64, K_snapshot_digest)
    if digest_ok(a, objective) == 0 or digest_ok(a, snapshot) == 0:
        return ERR_DIGEST
    generation = integer(s, a, member(a, 64, K_generation))
    if generation == 0:
        return ERR_GENERATION
    if length(o) != 240:
        return ERR_EXTENT
    store_word(o, 0, n)
    store_word(o, 8, generation)
    store_word(o, 16, cap)
    store_word(o, 24, budget)
    store_digest(a, o, objective, 32)
    store_digest(a, o, snapshot, 64)
    store_id(a, o, utility, 96)
    store_word(o, 232, resource)
    return 240

def numeric_bound(x:u64) -> u64:
    if x <= 4294967296000000 or x >= 18442449106413551616:
        return 1
    return 0

def path_domain(s:readbuf, a:readbuf, events:u64, terminal:u64) -> u64:
    if numeric_bound(terminal) == 0:
        return ERR_BOUNDS
    item = load_word(a, events + 24)
    while item != 18446744073709551615:
        er = node_offset(item)
        ev_digest = member(a, er, K_event_digest)
        previous = load_word(a, events + 24)
        while previous != item:
            old = node_offset(previous)
            if same_string(a, ev_digest, member(a, old, K_event_digest)) == 1:
                return ERR_EVENT_DUPLICATE
            previous = load_word(a, old + 16)
        if integer(s, a, member(a, er, K_discount_q32)) > 4294967296:
            return ERR_DISCOUNT
        if numeric_bound(integer(s, a, member(a, er, K_instant_q32))) == 0:
            return ERR_BOUNDS
        item = load_word(a, er + 16)
    return 0

def finish_candidates(s:readbuf, a:readbuf) -> u32:
    check = shape_check(s, a)
    if check != 0:
        return check
    candidates = member(a, 64, K_candidates)
    item = load_word(a, candidates + 24)
    while item != 18446744073709551615:
        if string_eq(a, member(a, node_offset(item), K_id), K_ABSTAIN) == 1:
            return 0
        item = load_word(a, node_offset(item) + 16)
    return ERR_MISSING_ABSTAIN

def candidate_project(s:readbuf, a:readbuf, o:mutbuf, ordinal:u64) -> u32:
    check = shape_check(s, a)
    if check != 0:
        return check
    candidates = member(a, 64, K_candidates)
    n = load_word(a, candidates + 32)
    if n < 1 or n > 128 or ordinal >= n:
        return ERR_SCHEMA
    record = array_item(a, candidates, ordinal)
    id = member(a, record, K_id)
    if stable(a, id) == 0:
        return ERR_ID
    previous = load_word(a, candidates + 24)
    while node_offset(previous) != record:
        other = node_offset(previous)
        if same_string(a, id, member(a, other, K_id)) == 1:
            return ERR_DUPLICATE
        previous = load_word(a, other + 16)
    cost = integer(s, a, member(a, record, K_resource_cost_q32))
    risk = integer(s, a, member(a, record, K_risk_q32))
    uncertainty = integer(s, a, member(a, record, K_uncertainty_q32))
    if cost > 9223372036854775807 or risk > 4294967296 or uncertainty > 4294967296:
        return ERR_COST
    verification = member(a, record, K_verification_digest)
    support = member(a, record, K_support_digest)
    if digest_ok(a, verification) == 0 or digest_ok(a, support) == 0:
        return ERR_DIGEST
    verified = choose(load_word(a, member(a, record, K_verified)) == 2, 1, 0)
    terminal = integer(s, a, member(a, record, K_terminal_q32))
    events = member(a, record, K_events)
    count = load_word(a, events + 32)
    item = load_word(a, events + 24)
    if string_eq(a, id, K_ABSTAIN) == 1:
        if verified != 1 or cost != 0 or risk != 0 or uncertainty != 0 or terminal != 0:
            return ERR_ABSTAIN
        while item != 18446744073709551615:
            er = node_offset(item)
            if integer(s, a, member(a, er, K_instant_q32)) != 0:
                return ERR_ABSTAIN
            item = load_word(a, er + 16)
    item = load_word(a, events + 24)
    while item != 18446744073709551615:
        er = node_offset(item)
        if digest_ok(a, member(a, er, K_event_digest)) == 0 or digest_ok(a, member(a, er, K_preference_digest)) == 0:
            return ERR_DIGEST
        item = load_word(a, er + 16)
    if count < 1 or count > 512:
        return ERR_HORIZON
    domain = path_domain(s, a, events, terminal)
    if domain != 0:
        return domain
    size = 248 + count * 80
    if length(o) < size or length(o) > 41208:
        return ERR_EXTENT
    store_id(a, o, id, 0)
    store_word(o, 136, verified)
    store_digest(a, o, verification, 144)
    store_digest(a, o, support, 176)
    store_word(o, 208, cost)
    store_word(o, 216, risk)
    store_word(o, 224, uncertainty)
    store_word(o, 232, terminal)
    store_word(o, 240, count)
    offset = 248
    item = load_word(a, events + 24)
    while item != 18446744073709551615:
        er = node_offset(item)
        store_digest(a, o, member(a, er, K_event_digest), offset)
        store_digest(a, o, member(a, er, K_preference_digest), offset + 32)
        store_word(o, offset + 64, integer(s, a, member(a, er, K_instant_q32)))
        store_word(o, offset + 72, integer(s, a, member(a, er, K_discount_q32)))
        offset = offset + 80
        item = load_word(a, er + 16)
    return size
''']
    text="\n".join(s)
    maps={"K_"+x:CODES[x] for x in FIELDS}
    maps.update({"K_SCHEMA":CODES["hepta.hia.ndu.request.v1"],"K_PROB":CODES["probability"],
                 "K_NANO":CODES["nanoseconds"],"K_MICRO":CODES["microseconds"],"K_BYTES":CODES["bytes"],
                 "K_WORK":CODES["modeled-work"],"K_ABSTAIN":CODES["abstain"]})
    for i,n in enumerate(("ARENA","SHAPE","SCHEMA","UNITS","ID","DIGEST","GENERATION","EXTENT","DUPLICATE","COST","ABSTAIN","HORIZON","BOUNDS","EVENT_DUPLICATE","DISCOUNT","MISSING_ABSTAIN"),1):maps["ERR_"+n]=ERR+i
    import re
    return re.sub(r"\b(?:K|ERR)_[A-Za-z0-9_]+\b",lambda m:str(maps[m.group()]),text)
def document():
    nodes=ast.parse(source()).body
    names={n.name:n.name for n in nodes}
    sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes);functions=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body)
        functions.append({"name":n.name,"params":[b.param(v) for v in b.params],"returns":[b.returns],"effects":["read","write","trap"],"entry":"b0","blocks":b.blocks})
    return compact_authoring_cfg({"schema":"hepta.hia.program.v9","module":"ndu_q32_wire_binding","functions":functions})
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--check",action="store_true");a=p.parse_args()
    path=HERE/"q32_wire_binding.hepta";raw=render_assembly(document()).encode()
    if a.check:
        if path.read_bytes()!=raw:raise SystemExit("author source drift")
    else:path.write_bytes(raw)
if __name__=="__main__":main()
