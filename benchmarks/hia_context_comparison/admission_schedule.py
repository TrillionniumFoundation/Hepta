"""Compare independent serial and concurrent read-only admissions."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sample():
    counters = dict(row.split(": ") for row in Path("/proc/self/io").read_text().splitlines())
    return {"wall_ns": time.monotonic_ns(), "cpu_ns": time.process_time_ns(),
            **{k: int(counters[k]) for k in ("rchar", "syscr", "read_bytes")}}


def diff(before, after):
    return {k: after[k] - before[k] for k in before}


def main():
    root = Path.cwd().resolve()
    manifest, pin, output, index = sys.argv[1:]
    output = Path(output).resolve()
    require(sys.flags.isolated and sys.dont_write_bytecode
            and root != output and root not in output.parents, "observer")
    output.mkdir(mode=0o700, exist_ok=False)
    os.umask(0o077)
    sys.path.insert(0, str(root))
    import runpy
    # This script has its own package-source-map. Use the original script
    # entry, which loads the separately checked admission module itself.
    entry = root / "experiments/hia_current_mcp_package/run_current_mcp_package.py"
    entry_hash = "4c50cbfd36659a9f878fd22fb13b599fb878946b1b971a566f69e56ae7f94f92"
    require(sha256(entry.read_bytes()).hexdigest() == entry_hash, "package entry before")
    admission_module = runpy.run_path(str(entry))["admission_module"]
    require(sha256(entry.read_bytes()).hexdigest() == entry_hash, "package entry after")
    p = admission_module()
    a, b = p.current(), p.bridge()
    a.bootstrap(root, output)
    raw = Path(manifest).read_bytes()
    require(sha256(raw).hexdigest() == pin, "input identity")
    data = p.native().document(raw)
    p.validate_manifest(data, root, p.catalog(root).ROLE_PATHS)
    base, gen, packer = (data[k] for k in ("baseline", "generations", "slot_packer"))
    start = sample()
    context = a.CurrentG3(root, Path(base["folder"]), base["report_sha256"],
                          Path(gen["folder"]), gen["report_sha256"], output)
    initial = diff(start, sample())
    name = sorted(data["consumers"])[int(index)]
    row = data["consumers"][name]
    watch = {a.CurrentG3.recheck.__code__: "context", a.EvidenceTree.recheck.__code__: "tree"}
    mon = sys.monitoring
    key = mon.PROFILER_ID
    events = {k: [] for k in watch.values()}
    active = {}

    def entered(code, offset):
        active[code] = sample()

    def returned(code, offset, result):
        events[watch[code]].append(diff(active.pop(code), sample()))

    mon.use_tool_id(key, "read-only admission observer")
    try:
        mon.register_callback(key, mon.events.PY_START, entered)
        mon.register_callback(key, mon.events.PY_RETURN, returned)
        for code in watch:
            mon.set_local_events(key, code, mon.events.PY_START | mon.events.PY_RETURN)
        start = sample()
        image, metadata, captures = b.admit_bridge(context, Path(row["bridge_folder"]),
            row["bridge_report_sha256"], Path(row["consumer_folder"]), row["consumer_report_sha256"],
            Path(packer["folder"]), packer["report_sha256"])
        for item in captures:
            item.recheck()
        elapsed = diff(start, sample())
    finally:
        for code in watch:
            mon.set_local_events(key, code, 0)
        mon.register_callback(key, mon.events.PY_START, None)
        mon.register_callback(key, mon.events.PY_RETURN, None)
        mon.free_tool_id(key)
    require(not active and metadata["image_sha256"] == sha256(image).hexdigest()
            and metadata["source_sha256"] == row["source_sha256"], "measured subject")
    facts = {"setup": initial, "one_role": elapsed, "events": events, "input_sha256": pin,
             "role": name, "source_sha256": metadata["source_sha256"], "experiment_only": True,
             "image_sha256": metadata["image_sha256"], "source_record": row["consumer_report_sha256"],
             "bridge_record": row["bridge_report_sha256"],
             "driver_sha256": sha256(Path(__file__).read_bytes()).hexdigest()}
    dst = output / "profile.json"
    with dst.open("x") as stream:
        json.dump(facts, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(facts["role"], elapsed, {key: (len(rows), sum(r["rchar"] for r in rows),
          sum(r["wall_ns"] for r in rows)) for key, rows in events.items()}, sha256(dst.read_bytes()).hexdigest())


def compare():
    import subprocess
    from concurrent.futures import ThreadPoolExecutor
    os.umask(0o077)
    manifest, pin, output = sys.argv[1:]
    output = Path(output).resolve()
    output.mkdir(mode=0o700, exist_ok=False)
    require(sha256(Path(manifest).read_bytes()).hexdigest() == pin, "package identity")
    selected = (0, 20, 40, 61)
    observations = {"driver_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
                    "manifest_sha256": pin, "roles": list(selected), "experimental": True, "runs": []}
    for jobs in (1, 4):
        def invoke(i):
            path = output / f"workers-{jobs}-role-{i}"
            with (output / (path.name + ".log")).open("xb") as f:
                subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                                manifest, pin, str(path), str(i)], cwd=Path.cwd(),
                               check=True, stdout=f, stderr=subprocess.STDOUT)
            raw = (path / "profile.json").read_bytes()
            row = json.loads(raw)
            require(row["input_sha256"] == pin and row["driver_sha256"] == observations["driver_sha256"],
                    "binding")
            record = {k: row[k] for k in ("role", "source_sha256", "source_record", "bridge_record",
                                          "image_sha256", "setup", "one_role")}
            record["report_sha256"] = sha256(raw).hexdigest()
            record["counts"] = {k: len(v) for k, v in row["events"].items()}
            return record
        start = time.monotonic_ns()
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            items = list(pool.map(invoke, selected))
        measured = time.monotonic_ns() - start
        print(jobs, measured, flush=True)
        observations["runs"].append({"jobs": jobs, "wall_ns": measured, "records": items})
    left, right = observations["runs"]
    for a, b in zip(left["records"], right["records"], strict=True):
        require(all(a[k] == b[k] for k in ("role", "source_sha256", "source_record", "bridge_record",
                                          "image_sha256", "counts")), "admissions disagree")
    require(sha256(Path(manifest).read_bytes()).hexdigest() == pin, "source drift")
    out = output / "compare.json"
    with out.open("x") as f:
        json.dump(observations, f, sort_keys=True, indent=2)
        f.write("\n")
    print(left["wall_ns"] / right["wall_ns"], sha256(out.read_bytes()).hexdigest())


if __name__ == "__main__":
    if len(sys.argv) == 4:
        compare()
    else:
        main()
