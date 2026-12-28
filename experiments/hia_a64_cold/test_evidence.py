"""Exercise rejection paths with conventional and edited compiler receipts."""
import argparse
from copy import deepcopy
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit
from audit import need, pin, record


def rejected(call, *args):
    try:
        call(*args)
    except ValueError:
        return
    raise AssertionError("unexpected acceptance by "+call.__name__)


def check():
    first, second = audit.retained()
    delta = record.delta(second)
    observed = audit.load(HERE/"trace.json", audit.TRACE)
    older, large = audit.prior(first)
    changed = deepcopy(first)
    edits = 0

    def change(obj, key, value, call, *args):
        nonlocal edits
        previous = obj[key]
        need(previous != value, "changed control")
        obj[key] = value
        try:
            rejected(call, *args)
        finally:
            obj[key] = previous
        edits += 1

    boot = changed["boot"]
    images = changed["images"]
    runs = changed["device"]["runs"]
    for obj, k, value in ((boot, "steps", 1), (boot, "caller_bytes", 0), (boot["model"], "functions", 58),
                          (changed["sources"], "cold.hepta", "0"*64), (images["cold"], "executable_sha256", "0"*64)):
        change(obj, k, value, audit.prior, changed)
    for obj, k, value in ((observed, "manifest_keys", ["adb", "device", "linker"]),
                          (observed["counts"], "adb", 1596), (observed["binaries"], "git", "0"*64),
                          (observed, "results_sha256", audit.FIRST),
                          (changed["host_process_requests"], "git-show", 53)):
        change(obj, k, value, audit.host, changed, observed)
    for obj, k, value in ((images["generation1"], "text_offset", 4272), (runs[2], "loaded_after", None),
                          (runs[27], "status", 85), (runs[140], "stdout_bytes", 1),
                          (runs[143]["rows"][0], "area", 16), (runs[0]["rows"][3], "elapsed_ns", 0),
                          (changed["device"], "cleanup_confirmed", False)):
        change(obj, k, value, audit.hardware, changed)
    for obj, k, value in ((changed["phases"][0], "tool", "generation3"),
                          (changed["phases"][-1], "sparse", True),
                          (runs[1]["rows"][0], "output_sha256", "0"*64),
                          (runs[4]["rows"][2], "output_sha256", "0"*64),
                          (runs[7]["rows"][3], "output_sha256", "0"*64),
                          (runs[35]["rows"][1], "rc", 4),
                          (runs[35]["rows"][0], "input_sha256", runs[35]["rows"][1]["input_sha256"])):
        change(obj, k, value, audit.generated, changed)
    artifacts = audit.generated(changed)
    for obj, k, value in ((runs[34]["rows"][6], "rc", 0), (runs[34]["rows"][-1], "rc", 0xffffffff),
                          (runs[25]["rows"][61], "output_sha256", "0"*64),
                          (runs[132]["rows"][0], "output_sha256", "0"*64),
                          (runs[11]["rows"][0], "output_sha256", "0"*64)):
        change(obj, k, value, audit.comparison, changed, older, large, artifacts)
    change(changed["scalar_objects"], next(iter(changed["scalar_objects"])), "0"*64, audit.verify, changed)
    change(delta, "boot_ns", boot["elapsed_ns"], record.recover, first, delta)
    change(delta, "runs", delta["runs"][:-1], record.recover, first, delta)
    change(delta["runs"][0][1], 0, -1, record.recover, first, delta)
    change(delta["runs"][0], 0, "aa", record.recover, first, delta)
    rejected(record.recover, first, record.delta(first))
    need(changed == first and record.recover(first, delta) == second, "unchanged evidence")
    print("PASS", edits+1, "independent rejection checks")


def source(root):
    sys.path.insert(0, str(root))
    import run_cold as r
    raw, _, _, _ = r.inputs(root)
    unit = r.wide.admit(raw)
    sample = (root/r.n.cycle.link.prior.SRC/"bytesum.hepta").read_bytes()
    for inputs in (sample, raw):
        expected, _ = r.reference(inputs)
        for mode, result in enumerate(expected):
            actual, steps = r.interpreter.evaluate(unit, r.frame(inputs, mode))
            need(actual == result and steps > 0, "interpreter mode "+str(mode))
    for case in r.refusal_cases(sample)[:-2]:
        rejected(r.interpreter.evaluate, unit, case.src)
    for key, d, a, b in (("jump", 0, 0, 0), ("call", 1, 0, 0), ("add", 32, 0, 1), ("skip", 14, 0, 0),
                         ("movk", 0, 4, 0), ("ldr", 4, 5, 4), ("strb", 0, 1, 4096), ("ldr_w", 0, 1, 7)):
        rejected(r.layout.statement, key, d, a, b, 0, {0:2, 1:1 << 27})
    for text in (b"", b"abc", bytes(786436)):
        rejected(r.layout.expected, text)
    sparse = r.cold.assembly(sparse=True)
    expected = r.reference(sample, sparse=True)[0][0]
    actual, _ = r.interpreter.evaluate(r.wide.admit(sparse), r.frame(sample))
    need(actual == expected and pin(actual) != pin(r.reference(sample)[0][0]), "separate observer emission")
    print("PASS 8 HIA mode outputs, 18 malformed inputs, 11 operand or image controls, sparse observer")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    args = parser.parse_args()
    check()
    if args.root:
        source(args.root.resolve(strict=True))
