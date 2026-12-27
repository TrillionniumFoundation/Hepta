"""One frozen, paired HIA lifecycle experiment. No deployment and no Worker calls."""
from contextlib import contextmanager, ExitStack
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import random
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import clock_gettime_ns, CLOCK_MONOTONIC_RAW

COMMIT = "3f622aba742181d329ff87e59e1868bad097c658"
SELECTOR_PIN = "d1066aa358e6a8ef504be60519d7014360b8b649341698dd0d451a50df580b73"
CPU, SEED, ROUNDS, BATCH = 4, 4617, 3, 2**21
METHODS = ("direct", "v5", "leaf_v2")
ARMS = ("keep", "fresh_leaf", "adaptive")
HORIZONS = (1, 16, 64)
CASES = ("offset", "affine", "mix")


def now():
    return clock_gettime_ns(CLOCK_MONOTONIC_RAW)


def pin(root):
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", str(root), *args]).strip()
    if (git("rev-parse", "HEAD").decode() != COMMIT or
            git("status", "--porcelain", "--untracked-files=all") or
            not sys.flags.isolated or not sys.dont_write_bytecode):
        raise ValueError("require clean pinned Hepta checkout and Python -I -B")


def save(out, name, value):
    data = json.dumps(value, allow_nan=False, sort_keys=True, indent=2).encode() + b"\n"
    with (out / name).open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    return sha256(data).hexdigest()


def schedule():
    # Each policy occupies each position once per kernel and horizon.
    rng = random.Random(SEED)
    cells = [(case, n) for case in CASES for n in HORIZONS]
    fee_order = [(case, m) for case in CASES for m in METHODS[1:]] * ROUNDS
    rng.shuffle(fee_order)
    orders = {cell: rng.sample(ARMS, len(ARMS)) for cell in cells}
    groups = []
    for r in range(ROUNDS):
        for case, n in rng.sample(cells, len(cells)):
            seq = orders[case, n]
            groups.append(dict(round=r, case=case, batches=n, order=seq[r:] + seq[:r],
                               salt=(SEED + len(groups) * 71) & 255))
    return fee_order, groups


def design(first):
    fee_order, groups = schedule()
    return dict(schema="hia.lifecycle-design.v1", hepta=COMMIT, cpu=CPU, seed=SEED,
                script_sha256=rep.digest(Path(__file__).read_bytes()),
                calls_per_batch=BATCH, rounds=ROUNDS, selector_observation_sha256=SELECTOR_PIN,
                first_sha256=rep.FIRST[1], resident=["direct", "choose"],
                fee_order=fee_order, groups=groups, batch_salt="(group.salt+71*j)&255",
                fee_policy="scale all six FIRST costs by batches, then add one median setup+check+close fee per challenger",
                adaptive="native choose, VM and oracle agreement, compare with frozen action",
                arm="one decision, one fresh challenger or resident direct, 1024 checks, N equal batches, close fresh image",
                primary="sum paired wall ns across three kernels and three rounds per horizon",
                costs={k: rep.costs(first["cases"][k]["samples"]) for k in CASES},
                images={k: {m: first["cases"][k]["images"][m]["image_sha256"]
                            for m in METHODS} for k in CASES})


@contextmanager
def checked(case, method):
    program, plans, _ = kernels[case]
    expected = first["cases"][case]["images"][method]
    with TemporaryDirectory() as tmp, ExitStack() as stack:
        fn, image = bench.load(method, case, Path(tmp).resolve(), program, plans[method], stack)
        # The after-close observation cannot yet exist. All other fields must match before use.
        require(expected["matched_live_mapping_before_and_after"] is True and
                rep.wire(image) == rep.wire({k: v for k, v in expected.items()
                                            if k != "matched_live_mapping_before_and_after"}),
                "non-pinned plan, proof, text or image")
        yield fn
    require(rep.wire(image) == rep.wire(expected), "final image binding changed")


def check(timer, fn, case):
    require(timer.check(fn, kernels[case][2]) == 0, "1024-input validation failed")


def inputs(costs, fees, batches):
    args = [batches * x for x in costs]
    for i, m in enumerate(METHODS[1:], 3):
        args[i] += fees[m]
    return args


def bill(samples):
    return {k: {m: median([r["ns"] for r in samples if (r["case"], r["method"]) == (k, m)])
                for m in METHODS[1:]} for k in CASES}


def arm(group, policy, frozen, selector, choose):
    case, n = group["case"], group["batches"]
    decision = frozen[case][str(n)]
    check_sum = first["cases"][case]["batch_checksum"]
    counter, batches = bench.U64(), []
    begin = now()
    if policy == "adaptive":
        action = rep.observe(selector, choose, decision["args"])
        require(action == decision["action"], "unfrozen decision")
        method = METHODS[action]
    else:
        method = "direct" if policy == "keep" else "leaf_v2"
    picked = now()
    with ExitStack() as local:
        fn = resident[case] if method == "direct" else local.enter_context(checked(case, method))
        loaded = now()
        check(timer, fn, case)
        checked_at = now()
        for j in range(n):
            elapsed = timer.elapsed(fn, BATCH, (group["salt"] + 71*j) & 255, ctypes.byref(counter))
            require(elapsed > 0 and counter.value == check_sum, "bad timing or checksum")
            batches.append(elapsed)
        called = now()
    done = now()
    return dict(policy=policy, method=method, selection_ns=picked-begin, prepare_ns=loaded-picked,
                checks_ns=checked_at-loaded, invoke_ns=called-checked_at, close_ns=done-called,
                total_ns=done-begin, batch_ns=batches, checksum_each=check_sum)


def run(out):
    global timer
    require((platform.system(), platform.machine()) == ("Linux", "x86_64") and
            not any(k.startswith("HEPTA_HIA_") and v for k, v in os.environ.items()),
            "unconfigured Linux x86-64 required")
    os.sched_setaffinity(0, {CPU})
    require(os.sched_getaffinity(0) == {CPU}, "wrong affinity")
    out.mkdir()
    d = design(first)
    d_hash = save(out, "design.json", d)
    print("design", d_hash, flush=True)
    env = dict(python=platform.python_version(), os=platform.system(), kernel=platform.release(),
               cpu_model=next(v.split(":", 1)[1].strip() for v in Path("/proc/cpuinfo").read_text()
                              .splitlines() if v.startswith("model name")),
               tools={exe: bench.run(exe, "--version").splitlines()[0] for exe in ("gcc", "ld", "objcopy")})
    require(all(first["tools"][k] == v for k,v in env["tools"].items()), "tools differ from FIRST")
    receipt_raw = (rep.HERE / "OBSERVATION.json").read_bytes()
    require(rep.digest(receipt_raw) == SELECTOR_PIN, "selector observation changed")
    reference = json.loads(receipt_raw)
    source = (rep.HERE / "choose.hepta").read_bytes()
    require(rep.digest(source) == reference["selector_source_sha256"], "selector source changed")
    with TemporaryDirectory() as tmp, ExitStack() as stack:
        timer = bench.runner(Path(tmp).resolve())
        cold = now()
        selector = rep.assemble_program(source)
        choose, receipt = stack.enter_context(rep.native(selector))
        target = reference["selector"]
        require(rep.wire(receipt) == rep.wire({k:v for k,v in target.items()
                if k != "matched_live_mapping_before_and_after"}), "selector identity mismatch")
        selector_ns = now() - cold
        direct_ns = {}
        for case in CASES:
            row = first["cases"][case]
            program = rep.assemble_program((bench.HERE / (case + ".hepta")).read_bytes())
            expected = [rep.execute_program(program, "calculate", [x])["result"] for x in range(256)]
            require(program.sha256 == row["core_sha256"] and
                    sum(expected) * (BATCH//256) == row["batch_checksum"], "Core or batch changed")
            kernels[case] = program, bench.plans(program), (ctypes.c_uint8 * 256)(*expected)
            start = now()
            resident[case] = stack.enter_context(checked(case, "direct"))
            check(timer, resident[case], case)
            direct_ns[case] = now() - start
        samples = []
        for case, m in d["fee_order"]:
            start = now()
            with checked(case, m) as candidate:
                check(timer, candidate, case)
            samples.append(dict(case=case, method=m, ns=now()-start))
        fees = bill(samples)
        calibration = dict(schema="hia.lifecycle-calibration.v1", environment=env, design_sha256=d_hash,
                           selector_cold_ns=selector_ns, direct_start_ns=direct_ns, samples=samples,
                           median_ns=fees, selector_subject=target["subject"])
        cal_hash = save(out, "calibration.json", calibration)
        print("calibration", cal_hash, fees, flush=True)
        frozen = {}
        for case in CASES:
            frozen[case] = {}
            for n in HORIZONS:
                args = inputs(d["costs"][case], fees[case], n)
                action = rep.observe(selector, choose, args)
                frozen[case][str(n)] = dict(args=args, action=action, method=METHODS[action])
        record = dict(schema="hia.lifecycle-selection.v1", calibration_sha256=cal_hash, choices=frozen)
        freeze_hash = save(out, "selection.json", record)
        print("selection", freeze_hash, frozen, flush=True)
        # Evaluation cannot feed either its timings or outcomes into a later decision.
        rows = []
        for i, group in enumerate(d["groups"]):
            require(os.sched_getaffinity(0) == {CPU}, "affinity changed")
            rows.append([arm(group, policy, frozen, selector, choose) for policy in group["order"]])
        closing = now()
    closed_ns = now()-closing
    require(rep.wire(receipt) == rep.wire(target), "selector final binding changed")
    pin(root)
    for name, digest in [("design", d_hash), ("calibration", cal_hash), ("selection", freeze_hash)]:
        require(rep.digest((out / (name + ".json")).read_bytes()) == digest, "freeze changed")
    result = dict(schema="hia.lifecycle-observation.v1", selection_sha256=freeze_hash,
                  resident_teardown_ns=closed_ns, matched_all_final_live_mappings=True,
                  groups=rows, general_speedup_established=False, adoption_authorized=False)
    print("result", save(out, "raw.json", result), flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("run.py CLEAN_HEPTA NEW_OUTPUT_DIRECTORY")
    root = Path(sys.argv[1]).resolve()
    pin(root)
    sys.path.insert(0, str(root))
    from experiments.hia_plan_selection import replay as rep
    bench, require = rep.bench, rep.require
    require(bench.CASES == CASES and rep.PLANS == METHODS, "candidate universe changed")
    first = rep.read_record(rep.FIRST)
    resident, kernels = {}, {}
    run(Path(sys.argv[2]))
