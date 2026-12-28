"""Run one authorized Android session, including two digest failure controls."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
from time import monotonic_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from flow import canonical, need, pin, run


def execute(root, manifest, output):
    need(not sys.flags.optimize and not output.exists() and not output.is_relative_to(root), "private output")
    output.mkdir(mode=0o700)
    sys.path.insert(0, str(root))
    from plan import Schedule, audit, r, scalar_q
    m = manifest.read_bytes()
    config = {k:json.loads(m)[k] for k in ("adb", "device")}
    prepared = r.handoff.basis()
    tools = r.n.device_tools(config, prepared)
    counts, git = r.n.process_audit(root, Path(tools["adb"]["resolved_binary"]))
    sources = {k:pin((HERE/k).read_bytes()) for k in ("plan.py", "flow.py", "run_resident.py")}
    doc = dict(schema="hepta.hia.a64-resident.v1", commit=prepared["commit"], prior=audit.FIRST,
               sources=sources, git_sha256=git, adb_sha256=tools["adb"]["sha256"], device={})
    try:
        with tempfile.TemporaryDirectory(dir=output) as work:
            tmp = Path(work)
            schedule = Schedule(root)
            seed = schedule.build(tmp)
            doc["plan"] = schedule.observations()
            doc.update(schedule.results)
            print("verified schedule", doc["plan"], flush=True)
            start = monotonic_ns()
            raw = run(tools, config["device"], scalar_q.require_shell_v2_feature, tmp, schedule.steps, seed,
                      schedule.wires, doc["device"])
            doc["device_session_ns"] = monotonic_ns()-start
            doc["measured"] = schedule.check(raw)
        need(doc["device"]["pin_rechecked"] and doc["device"]["cleanup_confirmed"] and
             schedule.sources == r.inputs(root) and manifest.read_bytes() == m and
             tools == r.n.device_tools(config, prepared) and
             all(pin((HERE/k).read_bytes()) == digest for k, digest in sources.items()), "unchanged inputs")
    except Exception as exc:
        doc["incomplete"] = type(exc).__name__
        (output/"incomplete.json").write_bytes(canonical(doc))
        raise
    doc["host_process_requests"] = dict(counts)
    data = canonical(doc)
    (output/"results.json").write_bytes(data)
    print("verified", len(data), pin(data), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "manifest", "output"):
        parser.add_argument("--"+key, type=Path, required=True)
    execute(*(p.resolve() for p in vars(parser.parse_args()).values()))
