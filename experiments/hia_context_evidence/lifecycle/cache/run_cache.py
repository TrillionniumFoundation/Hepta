"""Independent cached-lifetime comparison. Only CPU4's frozen calibration fees are reused."""
from contextlib import ExitStack
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BASE = "bb388204fe2c7d17becf6fdd85c7686999b3f064111ed1f7b71419190134a991"
FEE_PIN = "2431157086f61fcd7547581891ea0fde7ee16a3ed048dd06be4935549a02728c"
if sha256((HERE.parent / "run.py").read_bytes()).hexdigest() != BASE:
    raise ValueError("unreviewed lifecycle functions")
sys.path.insert(0, str(HERE.parent))
import run as exp
from run import CASES, METHODS, BATCH, now, checked, check, save

CPU, SEED = 2, 5617
ARMS = ("keep", "cached_leaf", "adaptive")


def design():
    # Reuse the original position-balanced schedule generator with these new inputs.
    exp.CPU, exp.SEED, exp.ARMS = CPU, SEED, ARMS
    d = exp.design(first)
    del d["fee_order"]
    d.update(schema="hia.lifecycle-cache-design.v1", base_script_sha256=BASE,
             script_sha256=rep.digest(Path(__file__).read_bytes()), calibration_sha256=FEE_PIN,
             fee_policy="CPU4 median until admitted, zero thereafter; retain CPU7 quartile spread and margin",
             arm="independent per-policy per-kernel cache, one load on miss, 1024 checks every arm, same batches, close at kernel's last request",
             primary="sum paired wall ns over the complete 27-request stream including all challenger closes")
    for i, group in enumerate(d["groups"]):
        group["final"] = all(g["case"] != group["case"] for g in d["groups"][i+1:])
    return d


def fees():
    data = (HERE.parent / "observations" / "calibration.json").read_bytes()
    require(rep.digest(data) == FEE_PIN, "prior calibration changed")
    frozen = json.loads(data)
    costs = exp.bill(frozen["samples"])
    require(costs == frozen["median_ns"], "fee mismatch")
    return costs


def choose_stream(d, estimates, pick):
    cached = {k:set() for k in CASES}
    decisions = []
    for g in d["groups"]:
        k = g["case"]
        fee = {m:(0 if m in cached[k] else estimates[k][m]) for m in METHODS[1:]}
        args = exp.inputs(d["costs"][k], fee, g["batches"])
        action = pick(args)
        decisions.append(dict(available_before=sorted(cached[k]), args=args, action=action,
                              method=METHODS[action]))
        if action:
            cached[k].add(METHODS[action])
    return decisions


def arm(g, policy, decision, selector, choose, stack):
    k = g["case"]
    checksum = first["cases"][k]["batch_checksum"]
    counter, batches = bench.U64(), []
    t0 = now()
    if policy == "adaptive":
        require(sorted(cache[policy,k]) == decision["available_before"], "cache history diverged")
        action = rep.observe(selector, choose, decision["args"])
        require(action == decision["action"], "action changed")
        method = METHODS[action]
    else:
        method = "direct" if policy == "keep" else "leaf_v2"
    t1 = now()
    local = cache[policy,k]
    miss = method != "direct" and method not in local
    if miss:
        owner = ExitStack()
        stack.callback(owner.close)
        local[method] = owner, owner.enter_context(checked(k, method))
    fn = resident[k] if method == "direct" else local[method][1]
    t2 = now()
    check(timer, fn, k)
    t3 = now()
    for j in range(g["batches"]):
        ns = timer.elapsed(fn, BATCH, (g["salt"] + 71*j) & 255, ctypes.byref(counter))
        require(ns > 0 and counter.value == checksum, "elapsed or batch checksum changed")
        batches.append(ns)
    t4 = now()
    released = []
    if g["final"]:
        for m, (owner, _) in local.items():
            owner.close()
            released.append(m)
        local.clear()
    t5 = now()
    return dict(policy=policy, method=method, built=miss, released=released, batch_ns=batches,
                checksum_each=checksum, selection_ns=t1-t0, prepare_ns=t2-t1, checks_ns=t3-t2,
                invoke_ns=t4-t3, close_ns=t5-t4, total_ns=t5-t0)


def measure(out):
    global timer, resident, cache
    require((platform.system(), platform.machine()) == ("Linux", "x86_64") and
            not any(k.startswith("HEPTA_HIA_") and v for k,v in os.environ.items()),
            "unconfigured Linux x86-64 required")
    os.sched_setaffinity(0, {CPU})
    require(os.sched_getaffinity(0) == {CPU}, "wrong affinity")
    out.mkdir()
    d = design()
    dh = save(out, "design.json", d)
    print("design", dh, flush=True)
    estimates = fees()
    env = dict(python=platform.python_version(), kernel=platform.release(), os=platform.system(),
               cpu_model=next(v.split(":",1)[1].strip() for v in Path("/proc/cpuinfo").read_text()
                              .splitlines() if v.startswith("model name")),
               tools={exe: bench.run(exe,"--version").splitlines()[0] for exe in ("gcc","ld","objcopy")})
    require(all(first["tools"][k] == v for k,v in env["tools"].items()), "tool versions changed")
    original = (rep.HERE / "OBSERVATION.json").read_bytes()
    require(rep.digest(original) == exp.SELECTOR_PIN, "selector observation changed")
    reference = json.loads(original)
    source = (rep.HERE / "choose.hepta").read_bytes()
    require(rep.digest(source) == reference["selector_source_sha256"], "selector source changed")
    resident, cache = {}, {(a,k):{} for a in ARMS for k in CASES}
    with TemporaryDirectory() as tmp, ExitStack() as stack:
        timer = bench.runner(Path(tmp).resolve())
        start = now()
        selector = rep.assemble_program(source)
        choose, receipt = stack.enter_context(rep.native(selector))
        target = reference["selector"]
        require(rep.wire(receipt) == rep.wire({k:v for k,v in target.items()
                if k != "matched_live_mapping_before_and_after"}), "wrong selector or proof")
        selector_ns = now()-start
        direct_ns = {}
        for k in CASES:
            p = rep.assemble_program((bench.HERE / (k+".hepta")).read_bytes())
            row = first["cases"][k]
            expected = [rep.execute_program(p, "calculate", [x])["result"] for x in range(256)]
            require(p.sha256 == row["core_sha256"] and sum(expected)*(BATCH//256) == row["batch_checksum"],
                    "wrong Core or reference checksum")
            exp.kernels[k] = p, bench.plans(p), (ctypes.c_uint8 * 256)(*expected)
            start = now()
            resident[k] = stack.enter_context(checked(k, "direct"))
            check(timer, resident[k], k)
            direct_ns[k] = now()-start
        decisions = choose_stream(d, estimates, lambda args: rep.observe(selector, choose, args))
        frozen = dict(schema="hia.lifecycle-cache-selection.v1", design_sha256=dh, choices=decisions,
                      direct_start_ns=direct_ns, selector_cold_ns=selector_ns, environment=env,
                      selector_subject=target["subject"], calibration_sha256=FEE_PIN)
        sh = save(out, "selection.json", frozen)
        print("selection", sh, [v["method"] for v in decisions], flush=True)
        rows = []
        for g, decision in zip(d["groups"], decisions, strict=True):
            require(os.sched_getaffinity(0) == {CPU}, "affinity changed")
            rows.append([arm(g, a, decision, selector, choose, stack) for a in g["order"]])
        require(not any(cache.values()), "unreleased candidate")
        closing = now()
    teardown_ns = now()-closing
    require(rep.wire(receipt) == rep.wire(target), "selector mapping changed")
    exp.pin(root)
    require(rep.digest((out/"design.json").read_bytes()) == dh and
            rep.digest((out/"selection.json").read_bytes()) == sh, "freeze changed")
    result = dict(schema="hia.lifecycle-cache-observation.v1", selection_sha256=sh, groups=rows,
                  resident_teardown_ns=teardown_ns, matched_all_final_live_mappings=True,
                  general_speedup_established=False, adoption_authorized=False)
    print("result", save(out,"raw.json",result), flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("run_cache.py CLEAN_HEPTA NEW_OUTPUT_DIRECTORY")
    root = Path(sys.argv[1]).resolve()
    exp.pin(root)
    sys.path.insert(0, str(root))
    from experiments.hia_plan_selection import replay as rep
    bench, require = rep.bench, rep.require
    require(bench.CASES == CASES and rep.PLANS == METHODS, "candidate universe changed")
    exp.rep, exp.bench, exp.require = rep, bench, require
    first = exp.first = rep.read_record(rep.FIRST)
    exp.kernels = {}
    measure(Path(sys.argv[2]))
