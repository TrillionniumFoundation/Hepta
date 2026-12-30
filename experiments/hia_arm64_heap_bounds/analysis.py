# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Static over-approximation. No application expressions or requests are executed."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json

CAP = (4 << 20)-16


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def structure(doc):
    table = {}
    calls = {}
    for fn in doc["functions"]:
        bound = sum(len(b["params"])+sum(len(ins["out"]) for ins in b["ops"]) for b in fn["blocks"])
        table[fn["name"]] = (1024+16*bound+4095)//4096
        calls[fn["name"]] = sorted({ins["attrs"]["function"] for b in fn["blocks"]
                                    for ins in b["ops"] if ins["op"] == "call"})
    seen = set()

    @lru_cache(None)
    def longest(name, ancestors=()):
        need(name not in ancestors,"recursive")
        seen.add(name)
        paths = [longest(child,ancestors+(name,)) for child in calls[name]]
        pages, route = max(paths,default=(0,()))
        return table[name]+pages, (name,)+route

    pages,route = longest("f0")
    return table, calls, dict(functions=len(table),reachable=len(seen),pages=pages,
                               frames=[(x,table[x]) for x in route],stack=4096*(1024+pages))


def paths(doc,calls):
    # Trace just owner identity and local loan begin/end, not application values.
    # Follow both alternatives. Keep allocation size only for immediate constants.
    functions = {f["name"]:f for f in doc["functions"]}
    interesting = {name for name,f in functions.items() if any(
        ins["op"] == "buffer.try_new" for b in f["blocks"] for ins in b["ops"])}
    sites = set()
    loops = set()
    while True:
        prev = len(interesting)
        interesting.update(name for name in calls if any(t in interesting for t in calls[name]))
        if len(interesting) == prev:
            break

    @lru_cache(None)
    def traces(name):
        f = functions[name]
        blocks = {b["id"]:b for b in f["blocks"]}
        need(all(p["type"] != "buffer" for p in f["params"]),"owner parameter")
        pending = [(f["entry"],(None,)*len(f["params"]),(),())]
        seen,answers = set(),set()
        while pending:
            block, owners, incoming, trail = current = pending.pop()
            prior = [(args,pos) for loc,args,pos in trail if loc == block]
            if len(prior) >= 2:
                continue
            if prior:
                before,at = prior[-1]
                need(before == owners, "loop-carried owner")
                iteration = incoming[at:]
                sizes,views = live(iteration)
                loops.add((name,block,len(sizes),max(map(len,views),default=0)))
                incoming += (("repeat",len(incoming),name+"."+block),)
            trail += ((block,owners,len(incoming)),)
            if current in seen:
                continue
            seen.add(current)
            need(len(incoming) <= 1024 and len(seen) <= 200000,"ownership cycle or volume")
            b = blocks[block]
            state = {p["name"]:v for p,v in zip(b["params"],owners,strict=True)}
            constants = {}
            states = [(state,incoming)]
            for op in b["ops"]:
                tag = op["op"]
                names = [v["name"] for v in op["out"]]
                args = op["args"]
                if tag == "const":
                    constants[names[0]] = op["attrs"]["value"]
                if tag == "buffer.try_new":
                    site = name+"."+block+"."+names[0]
                    sites.add(site)
                    size = constants.get(args[0])
                    more = []
                    for env,h in states:
                        key = len(h)
                        more.append((dict(env,**{names[0]:key}),h+(("new",key,site,size),)))
                    states = more
                elif tag == "call" and op["attrs"]["function"] in interesting:
                    child = op["attrs"]["function"]
                    more = []
                    for env,h in states:
                        for sub,key in traces(child):
                            offset = len(h)
                            shifted = tuple((e[0],e[1]+offset,*e[2:]) for e in sub)
                            new = dict(env)
                            if key is not None:
                                new[names[0]] = key+offset
                            more.append((new,h+shifted))
                    states = more
                elif tag in {"borrow.mut","borrow.read","loan.end","owner.drop"}:
                    follow = []
                    for env,h in states:
                        key = env.get(args[0])
                        if key is None:
                            need(tag != "owner.drop","unresolved owner")
                        elif tag.startswith("borrow."):
                            env = dict(env,**{names[0]:key})
                            h = h+(("open",key),)
                        else:
                            h = h+(("close" if tag == "loan.end" else "drop",key),)
                        follow.append((env,h))
                    states = follow
                else:
                    need(all(v["type"] != "buffer" for v in op["out"]),"unhandled owner")
            term = b["term"]
            for env,trace in states:
                if term["op"] == "ret":
                    key = None
                    if "buffer" in f["returns"]:
                        key = env[term["values"][0]]
                        need(key is not None,"lost return")
                    answers.add((trace,key))
                    continue
                need(term["op"] in ("branch","jump"),"terminal")
                edges = [term["then"],term["else"]] if term["op"] == "branch" else [term]
                for edge in edges:
                    pending.append((edge["target"],tuple(env.get(v) for v in edge["args"]),trace,trail))
        return answers
    final = traces("f0")
    need(all(ret is None for _,ret in final),"escaping owner")
    return [h for h,_ in final],sites,loops


def live(trace):
    owners = {}
    loans = Counter()
    sizes = {}
    views = []
    for event in trace:
        tag,key = event[:2]
        if tag == "new":
            need(key not in sizes,"owner key")
            sizes[key] = event[3]
            owners[key] = event[2]
            views.append(frozenset(owners))
        elif tag == "repeat":
            continue
        elif tag == "drop":
            need(key in owners and not loans[key],"live loan or duplicate drop")
            del owners[key]
        elif tag == "open":
            need(key in owners,"loan source")
            loans[key] += 1
        elif tag == "close":
            need(key in owners and loans[key] > 0,"loan accounting")
            loans[key] -= 1
        else:
            raise ValueError(tag)
    need(not owners and not any(loans.values()),"unbalanced path")
    return sizes,views


def peak_bound(sizes,views,peak):
    # Every unknown interval must be covered by a time when its bytes count
    # towards the recorded live peak. Charge a time only once. All arithmetic
    # uses unbounded integers. Overlap can only increase this upper bound.
    constants = sum(n for n in sizes.values() if n is not None)
    intervals = frozenset(i for i in sizes if sizes[i] is None)
    cost = []
    for v in views:
        remaining = peak - sum(sizes[i] or 0 for i in v)
        if remaining < 0:
            return None
        cost.append((v & intervals,remaining))

    @lru_cache(None)
    def cover(rest):
        if not rest:
            return 0
        first = min(rest)
        return min(price+cover(rest-group) for group,price in cost if first in group)
    return constants+cover(intervals)


def frame_check(doc,pages,calls,model):
    code,labels,symbols = model.statements(doc)
    for i,fn in enumerate(doc["functions"]):
        name = fn["name"]
        start = labels[f".Lf{i}"]
        end = (symbols[i][2]+symbols[i][3])//4
        delta = 4*start-symbols[i][2]
        need(symbols[i][0] == name and delta in (0,44) and (i or delta == 44),"outer wrapper")
        if delta:
            need(code[start-11:start-6] == ["movz x12, #1024","sub sp, sp, #1, lsl #12",
                   "str x30, [sp]","subs x12, x12, #1","b.ne .-12"],"probe pages")
            need(code[start-6:start] == ["add x10, sp, #16","add x11, sp, #1024, lsl #12",
                 "bl .+16","ldr x30, [sp]","add sp, sp, #1024, lsl #12","ret"],"arena initialization")
        frame = pages[name]
        need(code[start:start+2*frame] == ["sub sp, sp, #1, lsl #12","str x30, [sp]"]*frame,"frame")
        actual = set()
        changes = []
        for address in range(start+2*frame,end):
            ins = code[address]
            dest = ins.split(" ",1)[-1].split(",")[0]
            if dest in {"x10","x11","w10","w11"}:
                need(ins == "add x10, x10, x1","unexpected cursor destination")
                need(code[address-8:address+6] == [
                    "sub x2, x11, x10","movz x8, #64, lsl #16","cmp x2, x8",
                    "csel x2, x2, x8, ls","cmp x0, x2","cset x2, ls","csel x1, x0, xzr, ls",
                    "mov x0, x10","add x10, x10, x1","mov x3, x1","cbz x3, .+16",
                    "sub x3, x3, #1","strb wzr, [x0, x3]","cbnz x3, .-8"],"allocator")
                changes.append(address)
            if ins.startswith("bl "):
                need(ins.startswith("bl .Lf"),"call target")
                actual.add(doc["functions"][int(ins[6:])]["name"])
            if ins.startswith("add sp,"):
                need(ins == f"add sp, sp, #{frame}, lsl #12","release")
            need(not ins.startswith(("sub sp,", "mov sp,")), "dynamic stack")
        need(actual == set(calls[name]),"call map")
        sites = sum(op["op"] == "buffer.try_new" for block in fn["blocks"] for op in block["ops"])
        need(len(changes) == sites,"cursor update count")
    text = model.clang_text(code,labels)
    return model.expected(text,symbols)


def analyze(doc,checks,model,want):
    pages,calls,metrics = structure(doc)
    obj = frame_check(doc,pages,calls,model)
    need(sha256(obj).hexdigest() == want,"historical object")
    traces,sites,loops = paths(doc,calls)
    intervals = [live(t) for t in traces]
    digest = sha256(json.dumps(sorted(traces),separators=(",",":")).encode()).hexdigest()
    metrics.update(object=want,sites=len(sites),trace_count=len(traces),traces=digest,
                   peak_owners=max(len(time) for sizes,views in intervals for time in views),
                   repeats=sorted({fn for fn,_,_,_ in loops}),
                   max_new_per_iteration=max((count for _,_,count,_ in loops),default=0),
                   historical=[])
    if loops:
        metrics["first_repeat_minimum"] = min(
            sum(e[0] == "new" for e in t[:i]) for t in traces
            for i,item in enumerate(t) if item[0] == "repeat")
    else:
        metrics["attempt_sites_per_path"] = max(map(lambda pair:len(pair[0]),intervals))
    for observation in checks:
        rec = observation["vm_resources"]
        peak = rec["peak_bytes"]
        owners = rec["owners_created"]
        n = rec["allocations"]
        need(n == rec["allocation_attempts"] == rec["frees"] and owners == rec["owners_dropped"]
             and rec["live_bytes"] == 0,"historical accounting")
        trivial = n*peak
        upper = trivial
        if not loops or owners < metrics["first_repeat_minimum"]:
            candidates = []
            for sizes,views in intervals:
                if len(sizes) != owners or sum(v == 0 for v in sizes.values()) > owners-n:
                    continue
                bound = peak_bound(sizes,views,peak)
                if bound is not None:
                    candidates.append(bound)
            need(candidates,"history path")
            upper = min(upper,max(candidates))
        need(peak <= upper,"live lower bound")
        metrics["historical"].append(dict(case=observation["case"],owners=owners,nonempty=n,
                                           peak=peak,cumulative_upper=upper,fits_by_bound=upper <= CAP))
    return metrics
