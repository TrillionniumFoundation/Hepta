"""Compile, wrap and package the complete current MCP role set in a fresh evidence tree."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys


def check(test, message):
    if not test:
        raise ValueError(message)


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def canonical(path):
    check(path.is_absolute() and path.resolve(strict=True) == path, "absolute original directory required")
    return path


def capture(root, head):
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", root, *args], text=True).strip()

    check(git("rev-parse", "HEAD") == head and not git("status", "--porcelain=v1"), "clean exact checkout required")
    return git("rev-parse", "HEAD^{tree}")


def domain(root):
    doc = json.loads((root / "docs/HIA_MCP_CURRENT_AUTHOR_SOURCES_V1.json").read_bytes())
    roles = doc["author_closure"]["roles"]
    paths = sorted(set(roles.values()))
    check(len(paths) == len({Path(s).stem for s in paths}) == 62 and len(roles) == 64, "changed role domain")
    for path in paths:
        check(re.fullmatch(r"examples/hia_bootstrap/[a-z][a-z0-9_]{0,47}\.hepta", path), "unexpected source path")
        source = canonical(root / path)
        check(pin(source) == doc["files"][path]["sha256"], "changed role source")
    return {s: doc["files"][s]["sha256"] for s in paths}


def predecessor(folder, name, expected):
    path = canonical(folder / name)
    check(pin(path) == expected, "predecessor report mismatch")
    return {"folder": str(folder), "report_sha256": expected}


def command(root, program, args, output):
    script = root / "experiments" / program
    argv = [sys.executable, "-I", "-B", str(script), "--compiler-root", str(root), *args, "--output", str(output)]
    with (output.parent / (output.name + ".log")).open("xb") as stream:
        subprocess.run(argv, cwd=root, stdout=stream, stderr=subprocess.STDOUT, check=True)


def identity(folder, name, status, calls):
    receipt = folder / name
    digest = pin(receipt)
    doc = json.loads(receipt.read_bytes())
    check(doc["status"] == status and doc["completed_native_calls"] == calls, "incomplete native evidence")
    check(digest == pin(receipt), "receipt changed during read")
    return digest, doc


def build_role(root, context, work, name, source_pin):
    stem = Path(name).stem
    consumer = work / stem
    bridge = work / (stem + "-bridge")
    shared = []
    for label in ("baseline", "generations"):
        shared.extend(["--" + label, context[label]["folder"], "--" + label + "-report-sha256",
                       context[label]["report_sha256"]])
    command(root, "hia_word64_consumers/run_word64_consumer.py",
            [*shared, "--object", context["object"]["folder"], "--object-report-sha256",
             context["object"]["report_sha256"], "--source", str(root / name),
             "--source-sha256", source_pin, "--namespace", stem, "--parts", "4"], consumer)
    first, compiled = identity(consumer, "report.json", "CURRENT_G3_WORD64_COMPLETE_CONSUMER_COMPILED_UNEXECUTED", 10)
    check(compiled["source_sha256"] == source_pin, "input digest mismatch")
    print("compiled", stem, compiled["linked_image_sha256"], flush=True)
    packer = context["slot_packer"]
    command(root, "hia_word64_slot_bridge/run_word64_source_slot_bridge.py",
            [*shared, "--consumer", str(consumer), "--consumer-report-sha256", first,
             "--packer", packer["folder"], "--packer-report-sha256", packer["report_sha256"]], bridge)
    second, wrapped = identity(bridge, "bridge.json", "CURRENT_G3_WORD64_HIA_BRIDGED_CONSUMER_UNEXECUTED", 25)
    check(pin(consumer / "report.json") == first and pin(root / name) == source_pin, "consumer drift")
    print("bridged", stem, wrapped["image_bytes"], wrapped["image_sha256"], flush=True)
    return {"source_sha256": source_pin, "consumer_folder": str(consumer), "consumer_report_sha256": first,
            "bridge_folder": str(bridge), "bridge_report_sha256": second}


def write(path, doc):
    with path.open("x") as stream:
        json.dump(doc, stream, indent=2, sort_keys=True)
        stream.write("\n")
    return pin(path)


def main():
    check(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "python -I -B required")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--jobs", type=int, default=1)
    for label in ("baseline", "generations", "object", "slot-packer"):
        parser.add_argument("--" + label, required=True, type=Path)
        parser.add_argument("--" + label + "-report-sha256", required=True)
    args = parser.parse_args()
    root, work = canonical(args.root), args.output
    check(work.is_absolute() and work.resolve() == work and root not in work.parents
          and 1 <= args.jobs <= 16 and re.fullmatch("[0-9a-f]{40}", args.expected_head), "invalid build parameters")
    tree = capture(root, args.expected_head)
    paths = domain(root)
    context = {"schema": "hepta.audit.current-mcp-package-inputs.v1", "source_root": str(root)}
    for label in ("baseline", "generations", "object", "slot_packer"):
        folder = canonical(getattr(args, label))
        check(folder not in work.parents, "evidence overlaps a predecessor")
        context[label] = predecessor(folder, "chain.json" if label in ("baseline", "generations") else "report.json",
                                     getattr(args, label + "_report_sha256"))
    work.mkdir(mode=0o700)
    process = {"schema": "hepta.audit.mcp-native-rebuild.v1", "head": args.expected_head, "tree": tree,
               "status": "HOLD", "driver_sha256": pin(Path(__file__)), "failures": {},
               "services_executed": 0, "jobs": args.jobs, "receipts": {}}
    try:
        rows = process["receipts"]
        # Schedule larger subjects first. Each legacy driver uses its own fresh interpreter.
        with ThreadPoolExecutor(args.jobs) as pool:
            jobs = {pool.submit(build_role, root, context, work, name, paths[name]): name
                    for name in sorted(paths, key=lambda k: -(root / k).stat().st_size)}
            for job in as_completed(jobs):
                name = jobs[job]
                try:
                    rows[name] = job.result()
                    write(work / (Path(name).stem + ".receipt.json"), rows[name])
                except Exception as error:
                    process["failures"][name] = str(error)
                    print("HOLD", name, str(error), flush=True)
        check(set(rows) == set(paths) and not process["failures"], "incomplete native domain")
        check(capture(root, args.expected_head) == tree and domain(root) == paths, "checkout drift")
        manifest = work / "manifest.json"
        process["manifest_sha256"] = write(manifest, dict(context, consumers=rows))
        output = work / "products"
        command(root, "hia_current_mcp_package/run_current_mcp_package.py",
                ["--manifest", str(manifest), "--manifest-sha256", process["manifest_sha256"]], output)
        report = output / "package.json"
        result = json.loads(report.read_bytes())
        check(result["status"] == "CURRENT_MCP_THREE_NATIVE_ELFS_ASSEMBLED_UNEXECUTED"
              and sorted(p["complete_native_call_count"] for p in result["products"].values()) == [4, 4, 27],
              "package incomplete")
        for row in result["products"].values():
            check(pin(output / row["file"]) == row["sha256"], "changed package")
        check(capture(root, args.expected_head) == tree and domain(root) == paths, "source changed")
        process.update(status=result["status"], package_sha256=pin(report))
    finally:
        write(work / "build.json", process)
        print(process["status"], len(process["receipts"]), flush=True)


if __name__ == "__main__":
    main()
