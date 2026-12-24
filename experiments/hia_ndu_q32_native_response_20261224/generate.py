"""Deterministic author of the explicit native HIA advisory response writer."""
from pathlib import Path
import argparse,ast,re,sys
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
LITERALS={
 "HEAD":'{"advisory_candidate_id":',"NULL":'null',"AUTH":',"authority":"DENY_ALL","disposition":',
 "D0":'"InfeasibleExplicitAbstain"',"D1":'"UniqueParetoRecommendation"',"D2":'"ParetoSetRequiresSlowPath"',
 "EVAL_IDS":',"evaluated_candidate_ids":[',"EVAL_DIGEST":'],"evaluation_digest":',"POLICY":',"evaluation_policy_digest":',
 "GEN":',"generation":',"IDENTITY":',"identity":{"authority":"DENY_ALL","profile":"hia-direct-q32-owned-advisory-v1","provider_binding_digest":',
 "ID_END":',"safety_certificate":false,"schema":"hepta.hia.experimental.ndu-native-identity.v1"}',
 "OBJECTIVE":',"objective_digest":',"SCOPE":',"optimality_scope":"bounded-supplied-candidate-paths-only","pareto_candidate_ids":[',
 "PATHS":'],"paths":[',"PATH_ID":'{"id":',"PROJECTION":',"projection_count":0,"recursive_evidence_digest":',
 "COST":',"resource_cost_q32":',"RISK":',"risk_q32":',"SUPPORT":',"support_digest":',"VALUES":',"values_q32":[',
 "VERIFY":'],"verification_digest":',"CLOSE_OBJ":'}',"REJECTED":'],"rejected":[',"REJECT_ID":'{"id":',
 "REASONS":',"reasons":[',"R0":'"HardConstraintViolation"',"R1":'"RiskCeilingExceeded"',"R2":'"ResourceCeilingExceeded"',
 "REJECT_END":']}','REQUEST':'],"request_digest":',
 "SCHEMA":',"safety_certificate":false,"schema":"hepta.hia.experimental.ndu-response.v1","snapshot_digest":',
 "STATUS":',"status":"advisory","utility_profile_digest":',"TAIL":'}'}
CODES={n:i+1 for i,n in enumerate(LITERALS)}
def literals():
    out=["def lit(o:mutbuf, at:u64, mode:u64, code:u64) -> u64:"]
    for key,text in LITERALS.items():
        data=text.encode("ascii")
        out.append(f"    if code == {CODES[key]}:")
        out.append("        if mode == 1:")
        for off in range(0,len(data),8):
            chunk=data[off:off+8]
            if len(chunk)==8:out.append(f"            store_word(o, at + {off}, {int.from_bytes(chunk,'little')})")
            else:
                for i,c in enumerate(chunk,off):out.append(f"            store(o, at + {i}, {c})")
        out.append(f"        return at + {len(data)}")
    out.append("    return at");return "\n".join(out)
def powers():
    rows=["def pow10(i:u64) -> u64:"]
    for i in range(20):
        rows.extend([f"    if i == {i}:",f"        return {10**i}"])
    rows.append("    return 1");return "\n".join(rows)
def source():
    s=[literals(),powers(),r'''
def row_offset(i:u64) -> u64:
    return 248 + i * 296

def rank_in_offset(i:u64) -> u64:
    return 32 + i * 40

def rank_out_offset(i:u64) -> u64:
    return 32 + i * 16

def digest_nonzero(s:readbuf, at:u64) -> u64:
    if (load_word(s, at) | load_word(s, at + 8) | load_word(s, at + 16) | load_word(s, at + 24)) == 0:
        return 0
    return 1

def stable(s:readbuf, row:u64) -> u64:
    n = load_word(s, row)
    if n < 1 or n > 128:
        return 0
    i = 0
    while i < 128:
        c = byte(s, row + 8 + i)
        if i < n:
            if (c < 48 or c > 57) and (c < 65 or c > 90) and (c < 97 or c > 122) and c != 46 and c != 95 and c != 45 and c != 58:
                return 0
        else:
            if c != 0:
                return 0
        i = i + 1
    return 1

def id_less(s:readbuf, left:u64, right:u64) -> u64:
    i = 0
    while i < 128:
        a = byte(s, left + 8 + i)
        b = byte(s, right + 8 + i)
        if a < b:
            return 1
        if a > b:
            return 0
        i = i + 1
    return 0

def is_abstain(s:readbuf, row:u64) -> u64:
    if load_word(s, row) == 7 and load_word(s, row + 8) == 31078114724635233:
        return 1
    return 0

def val_bound(v:u64) -> u64:
    if v <= 4294967296000000 or v >= 18442449106413551616:
        return 1
    return 0

def reason_mask(verified:u64, risk:u64, cost:u64, cap:u64, budget:u64) -> u64:
    hard = choose(verified == 0, 1, 0)
    risk_over = choose(risk > cap, 2, 0)
    cost_over = choose(cost > budget, 4, 0)
    return hard | risk_over | cost_over

def row_ok(s:readbuf, rin:readbuf, rout:readbuf, i:u64, n:u64, total:u64, expected_start:u64, abstain:u64, cap:u64, budget:u64) -> u64:
    row = row_offset(i)
    if stable(s, row) == 0:
        return 0
    if i > 0 and id_less(s, row_offset(i - 1), row) == 0:
        return 0
    orig = load_word(s, row + 136)
    if orig >= n:
        return 0
    j = 0
    while j < i:
        if load_word(s, row_offset(j) + 136) == orig:
            return 0
        j = j + 1
    verified = load_word(s, row + 144)
    risk = load_word(s, row + 248)
    cost = load_word(s, row + 256)
    uncertainty = load_word(s, row + 264)
    horizon = load_word(s, row + 272)
    start = load_word(s, row + 280)
    projection = load_word(s, row + 288)
    if horizon < 1 or horizon > 512 or start != expected_start or start + horizon + 1 > total or projection != 0:
        return 0
    if verified > 1 or risk > 4294967296 or cost > 9223372036854775807 or uncertainty > 4294967296:
        return 0
    if digest_nonzero(s, row + 152) == 0 or digest_nonzero(s, row + 184) == 0 or digest_nonzero(s, row + 216) == 0:
        return 0
    values = 248 + n * 296 + start * 8
    first = load_word(s, values)
    j = 0
    while j <= horizon:
        if val_bound(load_word(s, values + 8 * j)) == 0:
            return 0
        j = j + 1
    if is_abstain(s, row) != choose(i == abstain, 1, 0):
        return 0
    if i == abstain and (verified != 1 or risk != 0 or cost != 0 or uncertainty != 0 or first != 0):
        return 0
    at = rank_in_offset(i)
    if load_word(rin, at) != first or load_word(rin, at + 8) != verified or load_word(rin, at + 16) != risk or load_word(rin, at + 24) != cost or load_word(rin, at + 32) != uncertainty:
        return 0
    mask = reason_mask(verified, risk, cost, cap, budget)
    if load_word(rout, rank_out_offset(i)) != mask:
        return 0
    return 1

def response_ok(s:readbuf, rin:readbuf, rout:readbuf) -> u64:
    if length(s) < 248 or length(rin) < 32 or length(rout) < 32:
        return 0
    n = load_word(s, 232)
    total = load_word(s, 240)
    if n < 1 or n > 128 or total < 2 * n or total > 8320:
        return 0
    if length(s) != 248 + n * 296 + total * 8 or length(rin) != 32 + n * 40 or length(rout) != 32 + n * 16:
        return 0
    if load_word(s, 224) == 0:
        return 0
    d = 0
    while d < 224:
        if digest_nonzero(s, d) == 0:
            return 0
        d = d + 32
    if load_word(rin, 0) != n:
        return 0
    abstain = load_word(rin, 8)
    cap = load_word(rin, 16)
    budget = load_word(rin, 24)
    if abstain >= n or cap > 4294967296 or budget > 9223372036854775807:
        return 0
    i = 0
    start = 0
    maximum = 0
    evaluated = 0
    while i < n:
        if row_ok(s, rin, rout, i, n, total, start, abstain, cap, budget) == 0:
            return 0
        row = row_offset(i)
        first = load_word(rin, rank_in_offset(i))
        mask = load_word(rout, rank_out_offset(i))
        if mask == 0:
            evaluated = evaluated + 1
            if first <= 9223372036854775807 and first > maximum:
                maximum = first
        start = start + load_word(s, row + 272) + 1
        i = i + 1
    if start != total or evaluated != load_word(rout, 16):
        return 0
    i = 0
    frontier = 0
    selected = 18446744073709551615
    while i < n:
        mask = load_word(rout, rank_out_offset(i))
        first = load_word(rin, rank_in_offset(i))
        flag = choose(mask == 0 and first == maximum, 1, 0)
        if flag != load_word(rout, rank_out_offset(i) + 8):
            return 0
        if flag == 1:
            frontier = frontier + 1
            selected = i
        i = i + 1
    if frontier != load_word(rout, 24) or frontier < 1:
        return 0
    disposition = choose(frontier == 1, 1, 2)
    if frontier != 1:
        selected = 18446744073709551615
    if evaluated == 1:
        disposition = 0
        selected = abstain
    if load_word(rout, 0) != disposition or load_word(rout, 8) != selected:
        return 0
    return 1

def put(o:mutbuf, at:u64, c:u64, mode:u64) -> u64:
    if mode == 1:
        store(o, at, c)
    return at + 1

def hexchar(c:u64) -> u64:
    return choose(c < 10, c + 48, c + 87)

def emit_digest(s:readbuf, o:mutbuf, offset:u64, at:u64, mode:u64) -> u64:
    at = put(o, at, 34, mode)
    i = 0
    while i < 32:
        c = byte(s, offset + i)
        at = put(o, at, hexchar(c >> 4), mode)
        at = put(o, at, hexchar(c & 15), mode)
        i = i + 1
    return put(o, at, 34, mode)

def emit_id(s:readbuf, o:mutbuf, row:u64, at:u64, mode:u64) -> u64:
    at = put(o, at, 34, mode)
    n = load_word(s, row)
    i = 0
    while i < n:
        at = put(o, at, byte(s, row + 8 + i), mode)
        i = i + 1
    return put(o, at, 34, mode)

def decimal(o:mutbuf, at:u64, value:u64, mode:u64) -> u64:
    i = 19
    started = False
    going = True
    while going:
        p = pow10(i)
        digit = 0
        while value >= p:
            value = value - p
            digit = digit + 1
        if digit != 0 or started or i == 0:
            at = put(o, at, digit + 48, mode)
            started = True
        if i == 0:
            going = False
        else:
            i = i - 1
    return at

def signed_decimal(o:mutbuf, at:u64, value:u64, mode:u64) -> u64:
    if value > 9223372036854775807:
        at = put(o, at, 45, mode)
        value = 0 - value
    return decimal(o, at, value, mode)

def emit_ids(s:readbuf, rout:readbuf, o:mutbuf, at:u64, mode:u64, frontier:u64) -> u64:
    n = load_word(s, 232)
    i = 0
    count = 0
    while i < n:
        p = rank_out_offset(i)
        admitted = load_word(rout, p) == 0
        if frontier == 1:
            admitted = load_word(rout, p + 8) == 1
        if admitted:
            if count != 0:
                at = put(o, at, 44, mode)
            at = emit_id(s, o, row_offset(i), at, mode)
            count = count + 1
        i = i + 1
    return at

def emit_path(s:readbuf, o:mutbuf, row:u64, at:u64, mode:u64) -> u64:
    at = lit(o, at, mode, K_PATH_ID)
    at = emit_id(s, o, row, at, mode)
    at = lit(o, at, mode, K_PROJECTION)
    at = emit_digest(s, o, row + 216, at, mode)
    at = lit(o, at, mode, K_COST)
    at = decimal(o, at, load_word(s, row + 256), mode)
    at = lit(o, at, mode, K_RISK)
    at = decimal(o, at, load_word(s, row + 248), mode)
    at = lit(o, at, mode, K_SUPPORT)
    at = emit_digest(s, o, row + 184, at, mode)
    at = lit(o, at, mode, K_VALUES)
    base = 248 + load_word(s, 232) * 296 + load_word(s, row + 280) * 8
    horizon = load_word(s, row + 272)
    i = 0
    while i <= horizon:
        if i != 0:
            at = put(o, at, 44, mode)
        at = signed_decimal(o, at, load_word(s, base + 8 * i), mode)
        i = i + 1
    at = lit(o, at, mode, K_VERIFY)
    at = emit_digest(s, o, row + 152, at, mode)
    return lit(o, at, mode, K_CLOSE_OBJ)

def emit_paths(s:readbuf, o:mutbuf, at:u64, mode:u64) -> u64:
    n = load_word(s, 232)
    ordinal = 0
    while ordinal < n:
        i = 0
        while load_word(s, row_offset(i) + 136) != ordinal:
            i = i + 1
        if ordinal != 0:
            at = put(o, at, 44, mode)
        at = emit_path(s, o, row_offset(i), at, mode)
        ordinal = ordinal + 1
    return at

def emit_rejected(s:readbuf, rout:readbuf, o:mutbuf, at:u64, mode:u64) -> u64:
    n = load_word(s, 232)
    i = 0
    count = 0
    while i < n:
        mask = load_word(rout, rank_out_offset(i))
        if mask != 0:
            if count != 0:
                at = put(o, at, 44, mode)
            at = lit(o, at, mode, K_REJECT_ID)
            at = emit_id(s, o, row_offset(i), at, mode)
            at = lit(o, at, mode, K_REASONS)
            reasons = 0
            if (mask & 1) != 0:
                at = lit(o, at, mode, K_R0)
                reasons = reasons + 1
            if (mask & 2) != 0:
                if reasons != 0:
                    at = put(o, at, 44, mode)
                at = lit(o, at, mode, K_R1)
                reasons = reasons + 1
            if (mask & 4) != 0:
                if reasons != 0:
                    at = put(o, at, 44, mode)
                at = lit(o, at, mode, K_R2)
            at = lit(o, at, mode, K_REJECT_END)
            count = count + 1
        i = i + 1
    return at

def emit_response(s:readbuf, rout:readbuf, o:mutbuf, mode:u64) -> u64:
    at = lit(o, 0, mode, K_HEAD)
    selected = load_word(rout, 8)
    if selected == 18446744073709551615:
        at = lit(o, at, mode, K_NULL)
    else:
        at = emit_id(s, o, row_offset(selected), at, mode)
    at = lit(o, at, mode, K_AUTH)
    disp = load_word(rout, 0)
    dc = choose(disp == 0, K_D0, choose(disp == 1, K_D1, K_D2))
    at = lit(o, at, mode, dc)
    at = lit(o, at, mode, K_EVAL_IDS)
    at = emit_ids(s, rout, o, at, mode, 0)
    at = lit(o, at, mode, K_EVAL_DIGEST)
    at = emit_digest(s, o, 160, at, mode)
    at = lit(o, at, mode, K_POLICY)
    at = emit_digest(s, o, 96, at, mode)
    at = lit(o, at, mode, K_GEN)
    at = decimal(o, at, load_word(s, 224), mode)
    at = lit(o, at, mode, K_IDENTITY)
    at = emit_digest(s, o, 192, at, mode)
    at = lit(o, at, mode, K_ID_END)
    at = lit(o, at, mode, K_OBJECTIVE)
    at = emit_digest(s, o, 32, at, mode)
    at = lit(o, at, mode, K_SCOPE)
    at = emit_ids(s, rout, o, at, mode, 1)
    at = lit(o, at, mode, K_PATHS)
    at = emit_paths(s, o, at, mode)
    at = lit(o, at, mode, K_REJECTED)
    at = emit_rejected(s, rout, o, at, mode)
    at = lit(o, at, mode, K_REQUEST)
    at = emit_digest(s, o, 0, at, mode)
    at = lit(o, at, mode, K_SCHEMA)
    at = emit_digest(s, o, 64, at, mode)
    at = lit(o, at, mode, K_STATUS)
    at = emit_digest(s, o, 128, at, mode)
    return lit(o, at, mode, K_TAIL)

def native_response(s:readbuf, rin:readbuf, rout:readbuf, o:mutbuf) -> u32:
    if response_ok(s, rin, rout) == 0:
        return 4294966971
    size = emit_response(s, rout, o, 0)
    if size > 1048576 or size > length(o):
        return 4294966972
    used = emit_response(s, rout, o, 1)
    return used
''']
    return re.sub(r"\bK_[A-Z0-9_]+\b",lambda m:str(CODES[m.group()[2:]]),"\n".join(s))
def document():
    nodes=ast.parse(source()).body;names={n.name:n.name for n in nodes}
    sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes);functions=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body)
        functions.append({"name":n.name,"params":[b.param(v) for v in b.params],"returns":[b.returns],"effects":["read","write","trap"],"entry":"b0","blocks":b.blocks})
    return compact_authoring_cfg({"schema":"hepta.hia.program.v9","module":"ndu_q32_native_response","functions":functions})
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--check",action="store_true");a=p.parse_args()
    path=HERE/"q32_native_response.hepta";raw=render_assembly(document()).encode()
    if a.check:
        if path.read_bytes()!=raw:raise SystemExit("response author changed")
    else:path.write_bytes(raw)
if __name__=="__main__":main()
