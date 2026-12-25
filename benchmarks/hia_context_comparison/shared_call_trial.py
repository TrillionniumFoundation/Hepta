"""Build an opt-in shadow compiler with a checked read-only call adaptation.

Only authored source is varied in memory. Re-run independent tests on the new
compiler. The stock source, installation, workload, and witnesses stay intact.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

PIN = "cb9167f7ccb31016b0b93e3b73fe09821dc56a27"
B3 = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return sha256(data).hexdigest()


def proposal(base):
    def edit(old, new):
        nonlocal base
        require(base.count(old) == 1, "not a unique source site " + old)
        base = base.replace(old, new)

    # Mode 2 defers the duplicated-mutbuf decision until the direct callee is
    # identified. Retain immediate refusal for owners, block edges and noncalls.
    edit("    n = args(s, w, 0)\n    account_nodes", """    mode = 0
    if op == @call@:
        mode = 2
    n = args(s, w, mode)
    account_nodes""")
    edit("                fail(w, 16)", """                if is_edge != 2 or t != 7:
                    fail(w, 16)""")
    edit("            loan_call(w, n)\n", "")
    edit("""            if x >= 128:
                fail(w, 23)
            else:
                if get(w, 432) == 0:""", """            if x >= 128:
                fail(w, 23)
            else:
                if get(w, 432) == 0:
                    loan_call(w, n, x)""")
    # The only permitted type adjustment is mutbuf passed to a readbuf
    # formal of a different function. Both use a two-word descriptor.
    edit("""                    if typ != get(w, fb + 48 + i * 8):
                        fail(w, 25)""", """                    formal = get(w, fb + 48 + i * 8)
                    caller = get(w, 72)
                    if typ != formal and (typ != 7 or formal != 6 or x == caller):
                        fail(w, 25)""")
    edit("def loan_call(w:mutbuf, n:u64) -> u64:\n    if get(w, 264) == 0:",
         """def loan_call(w:mutbuf, n:u64, callee:u64) -> u64:
    fb = FBASE + callee * FSTRIDE
    if n != get(w, fb + 24):
        return fail(w, 24)
    if get(w, 264) == 0:""")
    # Preserve loan_access and owner_free. The added case requires exactly
    # the same local mutable descriptor and read-only formals on both sides.
    edit("""                    if variable(w, v) >= 7 or variable(w, other) >= 7:
                        return fail(w, 62)""", """                    actual = variable(w, v)
                    prior = variable(w, other)
                    current_param = get(w, fb + 48 + i * 8)
                    prior_param = get(w, fb + 48 + j * 8)
                    caller = get(w, 72)
                    if (actual >= 7 or prior >= 7) and (v != other or actual != 7 or callee == caller or current_param != 6 or prior_param != 6):
                        return fail(w, 62)""")
    return base


def generate(repo):
    from tools import generate_hia_selfhost as g
    from hepta.hia_agent_assembly import render_assembly
    stock = (repo / "examples/hia_bootstrap/selfhost.hepta").read_bytes()
    require(render_assembly(g.document()[0]).encode() == stock, "check unmodified author")
    before = g.SOURCE
    try:
        g.SOURCE = proposal(before)
        doc, names = g.document()
        variant = render_assembly(doc).encode()
    finally:
        g.SOURCE = before
    require(variant != stock and len(variant) < 1048576, "new source expected")
    return stock, variant, {"functions": len(doc["functions"]),
                            "blocks": sum(len(f["blocks"]) for f in doc["functions"]),
                            "ops": sum(len(b["ops"]) for f in doc["functions"] for b in f["blocks"])}


def run(repo, b3, out):
    def clean():
        require(subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"]).decode().strip() == PIN
                and not subprocess.check_output(["git", "-C", repo, "status", "--porcelain"])
                and digest(b3.read_bytes()) == B3, "source identity")

    clean()
    out.mkdir(mode=0o700, exist_ok=False)
    sys.path.insert(0, str(repo))
    from tools.qualify_hia_selfhost import invoke
    stock, variant, sizes = generate(repo)
    (out / "candidate.hepta").write_bytes(variant)
    print(len(variant), sizes, flush=True)
    current = b3
    chain = []
    for step in range(1, 4):
        obs, image = invoke(out, "step-" + str(step), current, variant)
        n = obs.get("core_u32", 0)
        require(obs["status"] == "returned" and obs["source_unchanged"] and 0 < n <= len(image)
                and not obs["forbidden_compiler_modules_loaded"], "compile " + str(step)
                + str(obs.get("workspace_header", {})))
        current = out / ("C" + str(step))
        current.write_bytes(image[:n])
        chain.append({"size": n, "sha256": digest(image[:n]), "compiled_by": obs["artifact_sha256"],
                      "input_sha256": obs["input_sha256"]})
        print(step, n, chain[-1]["sha256"], flush=True)
    require(chain[1]["sha256"] == chain[2]["sha256"] != B3, "new stable compiler")
    obs, image = invoke(out, "rebuild-original", current, stock)
    require(obs["status"] == "returned" and obs["source_unchanged"]
            and digest(image[:obs["core_u32"]]) == B3, "rebuild original compiler")
    report = {"experiment": "read-only direct-call trial", "hepta": PIN, "b3": B3,
              "driver": digest(Path(__file__).read_bytes()), "baseline_source": digest(stock),
              "candidate_source": digest(variant), "sizes": sizes, "chain": chain,
              "regenerated_b3": True, "installed": False, "qualified_as_default": False}
    clean()
    (out / "summary.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    require(sys.flags.isolated and sys.dont_write_bytecode
            and not any(k.startswith("HEPTA_HIA_") for k in os.environ), "clean -I -B")
    run(*(Path(a).resolve() for a in sys.argv[1:]))
