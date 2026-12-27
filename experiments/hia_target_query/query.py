"""A single JSON request on stdin. No paths, object input, execution or mutation."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

if __package__ in ("", None):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.hia_target_query import targets

SCHEMA = "hia.target-query.v1"
MAX_REQUEST = 256 * 1024
MAX_SOURCE = 32 * 1024
MAX_PLAN = 64 * 1024
ACTIONS = dict(catalog=["action"], screen=["action","source"],
               review=["action","source","sidecar","selector","expect","line"])


def digest(raw):
    return sha256(raw).hexdigest()


def wire(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",",":"), allow_nan=False).encode()


class Refused(ValueError):
    def __init__(self, code, phase="request", **details):
        super().__init__(code)
        self.record = dict(code=code, phase=phase, **details)


def require(ok, code, phase="request", **details):
    if not ok:
        raise Refused(code, phase, **details)


def decode(raw):
    def unique(pairs):
        result = dict(pairs)
        require(len(result)==len(pairs), "E_DUPLICATE_KEY")
        return result

    def invalid(_):
        raise Refused("E_INVALID_NUMBER")

    require(type(raw) is bytes and 0 < len(raw) <= MAX_REQUEST, "E_REQUEST_SIZE")
    req = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                     parse_constant=invalid, parse_float=invalid)
    require(type(req) is dict and type(req.get("action")) is str and req["action"] in ACTIONS,
            "E_ACTION", allowed=sorted(ACTIONS))
    names = set(ACTIONS[req["action"]])
    require(set(req)==names or req["action"]=="screen" and set(req)==names|{"sidecar"},
            "E_FIELDS", required=sorted(names))
    return req


def inline(value, limit):
    require(type(value) is str, "E_TEXT")
    raw = value.encode()
    require(0 < len(raw) <= limit, "E_INPUT_SIZE", maximum=limit)
    return raw


def checked_source(source):
    from hepta import hia_agent_assembly as asm
    status = asm.diagnose_assembly(source)
    require(status["accepted"], "E_ASSEMBLY", "source", official=status["diagnostic"])
    program, mapping = asm.assemble_program_with_map(source)
    norm = asm.canonicalize_assembly(source)
    require(asm.assemble_program(norm["source"]).canonical_bytes == program.canonical_bytes
            and status["core_sha256"] == mapping["core_sha256"] == norm["core_sha256"] == program.sha256
            and mapping["source_sha256"] == digest(source), "E_CORE_IDENTITY", "source")
    return program, mapping["nodes"]


def select(req, catalog):
    selector = req["selector"]
    required = {"target","isa","abi","features"}
    require(type(selector) is dict and set(selector)==required and type(selector["target"]) is str,
            "E_SELECTOR", required=sorted(required))
    rows = catalog["targets"]
    target = selector["target"]
    require(target in rows, "E_TARGET", "target", supported=sorted(rows))
    route = rows[target]
    require(route["v5_review"] is not None, "E_NO_V5_REVIEW", "target",
            target=target, api_layout_plan=route["api_layout_plan"],
            registered_backend=route["registered_backend"])
    expected = route["v5_review"]["selector"]
    for key in ("isa","abi"):
        require(selector[key] == expected[key], "E_"+key.upper(), "target", expected=expected[key])
    require(selector["features"] == [], "E_CPU_FEATURES_UNKNOWN", "target", cpu_features=None)


def context(program, field, nodes):
    from hepta import hia_machine_plan as mp
    if field["kind"] == "instruction":
        return dict(scope="global", unique_core_location=None)
    name, value = field["function"], field["value"]
    same = [n for n in nodes if n.get("function")==name]
    definitions = [n for n in same if n["kind"] in ("value_definition","expanded_value_definition")
                   and "/blocks/" in n["path"] and n["value"]==value]
    require(len(definitions)==1, "E_DEFINITION", "mapping")
    positions = {n["path"]:n for n in same}
    i, fn = next((i,f) for i,f in enumerate(program.as_dict()["functions"]) if f["name"]==name)
    blockers = [dict(opcode=op["op"], origin=positions[f"/functions/{i}/blocks/{j}/ops/{k}"])
                for j,b in enumerate(fn["blocks"]) for k,op in enumerate(b["ops"])
                if op["op"] not in mp.LEAF_VALUE_OPS]
    # A singleton witness gives the inclusive lifetime, not permission to use this register.
    lifetime = None
    try:
        witness = mp.register_assignment_witness(program, {name:{value:mp.VALUE_REGISTERS[0]}},
                                                 allow_leaf_registers=True)
    except mp.MachinePlanRejected:
        pass
    else:
        interval, = witness["functions"][name]["intervals"]
        lifetime = {k:interval[k] for k in ("block","type","first","last")}
    return dict(scope="place", definition=definitions[0], singleton_lifetime=lifetime,
                excluded_leaf_opcodes=blockers[:16], excluded_leaf_total=len(blockers))


def single_row(source, plan, program, nodes, line, catalog):
    from tools import hia_plan_text as m
    from experiments.hia_plan_review import hia_plan_review as check
    rows = m.Reader(plan).rows
    require(type(line) is int and 1 <= line <= len(rows), "E_LINE", "sidecar")
    before = rows[line-1]
    key, _, token = before.rpartition(" ")
    place = key.startswith("place ") and len(key.split(" ")) == 2
    require((key in m.CHOICES or place) and re.fullmatch("[A-Za-z_][A-Za-z0-9_]{0,63}", token),
            "E_NOT_A_CHOICE", "sidecar", line=line)
    domain = list(m.LOCATIONS) if place else sorted(m.CHOICES[key])

    def edit(choice):
        changed = rows.copy()
        changed[line-1] = key + " " + choice
        return ("\n".join(changed)+"\n").encode("ascii")

    fault = None
    seed = plan
    try:
        parsed = m.parse(source, plan)
    except m.Rejected as exc:
        info = exc.details
        if info["code"] != "choice" or info["line"] != line or token in domain:
            raise
        # Only the final operand of this very row can be temporarily substituted.
        # The control below is one of the trials, never a repair preference.
        fault = info
        seed = edit(domain[0])
        parsed = m.parse(source, seed)
    bound, _, limits, lines, _ = parsed
    require(bound.canonical_bytes == program.canonical_bytes, "E_CORE_IDENTITY", "sidecar")
    if place:
        names = [(f,v) for (f,v), index in lines.items() if index == line]
        require(len(names)==1 and key=="place "+names[0][1], "E_FIELD", "sidecar", line=line)
        options = dict(function=names[0][0], value=names[0][1])
    else:
        options = dict(instruction=key)
    report = check.review(source, seed, expected_core_sha256=program.sha256,
                          expected_sidecar_sha256=digest(seed), **options)
    require(report["complete"] and report["trials"]==len(domain) and report["domain"]==domain
            and report["implementation_sha256"]==catalog["implementation_sha256"]
            and report["source_sha256"]==digest(source) and report["core_sha256"]==program.sha256
            and report["target"]==m.TARGET_LINE and report["limits"]==limits
            and report["selected"] is None and report["executed"] is False
            and report["deployment_authorized"] is False, "E_REVIEW_IDENTITY", "review")
    trials = [report["baseline"], *report["candidates"], *report["rejected"]]
    by_choice = {r["choice"]:r for r in trials}
    require(len(trials)==len(domain) and set(by_choice)==set(domain), "E_DOMAIN", "review")
    valid, excluded = [], []
    baseline = dict(before=before, line=line, feasible=False, error=fault) if fault else None
    for choice in domain:
        row = by_choice[choice].copy()
        candidate = edit(choice)
        require(row["line"]==line and row["after"]==key+" "+choice
                and row["sidecar_sha256"]==digest(candidate), "E_EDIT", "review")
        row["before"] = before
        if fault:
            row.pop("delta", None)
            row.pop("same_object", None)
        if row["feasible"]:
            require(row["object_checked"] and row["budgets_checked"] and row["admissible"]
                    and row["text_bytes"] <= limits["text"]
                    and row["max_local_frame_bytes"] <= limits["frame"]
                    and row["implementation_sha256"]==catalog["implementation_sha256"],
                    "E_RECEIPT", "review")
        if candidate == plan:
            baseline = row
        elif len(candidate) > MAX_PLAN:
            excluded.append(dict(choice=choice, line=line, before=before, after=row["after"],
                                 feasible=False, error=dict(code="client_size", maximum=MAX_PLAN)))
        else:
            (valid if row["feasible"] else excluded).append(row)
    require(baseline is not None, "E_BASELINE", "review")
    return dict(target=report["target"], plan=report["plan"],
                field=report["field"], context=context(program, report["field"], nodes),
                limits=limits, borrowed_exports=report["borrowed_exports"],
                caller_owns_allocation_validity=report["caller_owns_allocation_validity"],
                syntax_recovery=fault is not None, baseline=baseline, domain=domain,
                trials=len(domain), candidates=valid, rejected=excluded,
                disposition="alternatives" if valid else "no_feasible_change")


def process(req):
    require(not any(k.startswith(("HEPTA_", "HIA_")) for k in os.environ),
            "E_ENVIRONMENT", "evidence")
    try:
        catalog = targets.catalog()
    except (OSError, ValueError, RuntimeError, KeyError, ImportError):
        raise Refused("E_EVIDENCE", "evidence") from None
    catalog["request"] = dict(required=ACTIONS, screen_optional=["sidecar"],
                              max_request_bytes=MAX_REQUEST, max_source_bytes=MAX_SOURCE,
                              max_sidecar_bytes=MAX_PLAN)
    catalog["client_sha256"] = {p.name:digest(p.read_bytes()) for p in
                                (Path(__file__), Path(targets.__file__))}
    stamp = digest(wire(catalog))
    if req["action"]=="catalog":
        return dict(contract_sha256=stamp, catalog=catalog)
    if req["action"]=="review":
        select(req, catalog)
    source = inline(req["source"], MAX_SOURCE)
    plan = inline(req["sidecar"], MAX_PLAN) if "sidecar" in req else None
    program, nodes = checked_source(source)
    expect = dict(contract_sha256=stamp, core_sha256=program.sha256, source_sha256=digest(source),
                  sidecar_sha256=digest(plan) if plan is not None else None)
    if req["action"]=="screen":
        result = dict(routes=targets.screen(catalog, program, nodes))
        if plan is not None:
            from tools import hia_plan_text as m
            try:
                m.parse(source, plan)
            except m.Rejected as exc:
                result["sidecar_syntax"] = dict(parsed=False, diagnostic=exc.details)
            else:
                result["sidecar_syntax"] = dict(parsed=True, object_checked=False)
    else:
        expected = req["expect"]
        require(type(expected) is dict and set(expected)==set(expect), "E_EXPECT")
        for key, value in expect.items():
            require(expected[key] == value, "E_STALE", "binding", field=key)
        result = single_row(source, plan, program, nodes, req["line"], catalog)
    require(targets.evidence()==catalog["evidence"], "E_EVIDENCE", "evidence")
    return dict(expect=expect, **result)


def handle(raw):
    """Inline bytes only. Return JSON values. No candidate is ever applied."""
    reply = dict(schema=SCHEMA, executed=False, linked=False, selected=None,
                 writes_input=False, deployment_authorized=False)
    try:
        req = decode(raw)
        result = process(req)
    except Refused as exc:
        error = exc.record
    except (UnicodeError, json.JSONDecodeError, RecursionError, OverflowError):
        error = dict(code="E_ENCODING", phase="request")
    except (ValueError, TypeError, OSError, RuntimeError, KeyError, IndexError, ImportError) as exc:
        if hasattr(exc, "details") and type(exc.details) is dict:
            error = dict(code="E_SIDECAR", phase="sidecar", official=exc.details)
        else:
            error = dict(code="E_SOURCE_OR_BACKEND", phase="check", kind=type(exc).__name__)
            key, _, detail = str(exc).partition(": ")
            if re.fullmatch("E_HIA_[A-Z_0-9]+", key):
                error["official"] = dict(code=key, message=detail[:512])
    else:
        return dict(reply, ok=True, result=result)
    return dict(reply, ok=False, diagnostic=error, candidates=[])


if __name__ == "__main__":
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__):
        raise SystemExit("use python3 -I -B -S query.py")
    response = handle(sys.stdin.buffer.read(MAX_REQUEST+1))
    sys.stdout.buffer.write(wire(response)+b"\n")
    raise SystemExit(0 if response["ok"] else 2)
