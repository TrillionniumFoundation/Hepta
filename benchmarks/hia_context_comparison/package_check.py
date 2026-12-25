"""Compose the existing pinned MCP package from its original 62 source files.

Run only on the build host. Keep the original physical predecessors, reports,
and inodes in place. The development driver does not execute target services.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

PIN = "cb9167f7ccb31016b0b93e3b73fe09821dc56a27"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path, record):
    with path.open("x") as out:
        json.dump(record, out, indent=2, sort_keys=True, allow_nan=False)
        out.write("\n")


def run(args):
    os.umask(0o077)
    root = args.root.resolve(strict=True)
    d = args.output.resolve()
    require(sys.flags.isolated and sys.dont_write_bytecode and root not in d.parents and root != d,
            "use isolated Python, no bytecode, outside the repository")

    def check():
        require(subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"],
                                        text=True).strip() == PIN and not subprocess.check_output(
            ["git", "-C", root, "status", "--porcelain"]), "source revision or worktree")

    check()
    sys.path.insert(0, str(root))
    from tools.hia_mcp_author_closure import ROLE_PATHS
    paths = sorted(set(ROLE_PATHS.values()))
    require(len(ROLE_PATHS) == 64 and len(paths) == 62, "role domain")
    d.mkdir(mode=0o700, exist_ok=False)
    manifest = {"schema": "hepta.audit.current-mcp-package-inputs.v1", "source_root": str(root)}
    base = ["--compiler-root", str(root)]
    for key, option, filename in (("baseline", "baseline", "chain.json"),
                                  ("generations", "generations", "chain.json"),
                                  ("object", "object", "report.json"), ("slot_packer", "packer", "report.json")):
        location = getattr(args, option).resolve(strict=True)
        pin = getattr(args, option + "_sha256")
        require(digest(location / filename) == pin, "predecessor: " + key)
        manifest[key] = {"folder": str(location), "report_sha256": pin}
        if key in ("baseline", "generations"):
            base += ["--" + option, str(location), "--" + option + "-report-sha256", pin]

    def command(log, script, flags):
        with (d / log).open("xb") as stream:
            code = subprocess.run([sys.executable, "-I", "-B", str(root / "experiments" / script), *flags],
                                  cwd=root, stdout=stream, stderr=subprocess.STDOUT).returncode
        require(code == 0, log + " exit " + str(code))

    def item(i, path):
        label = "role" + str(i)
        src = root / path
        source_hash = digest(src)
        prior = args.prior.resolve(strict=True) if args.prior else None
        consumer = d / (label + "-consumer")
        bridge = d / (label + "-bridge")
        inherited = False
        if prior:
            previous = prior / consumer.name
            if (previous / "report.json").is_file():
                record = json.loads((previous / "report.json").read_bytes())
                if (record.get("source_sha256") == source_hash and record.get("completed_native_calls") == 10
                        and record.get("object_report_sha256") == args.object_sha256
                        and record.get("status") != "HOLD"):
                    consumer, inherited = previous, True
        if not inherited:
            command(label + "-consumer.log", "hia_word64_consumers/run_word64_consumer.py",
                    base + ["--object", manifest["object"]["folder"], "--object-report-sha256",
                            args.object_sha256, "--source", str(src), "--source-sha256", source_hash,
                            "--namespace", label, "--parts", "4", "--output", str(consumer)])
        cr = consumer / "report.json"
        row = json.loads(cr.read_bytes())
        require(row["source_sha256"] == source_hash and row["completed_native_calls"] == 10
                and row["object_report_sha256"] == args.object_sha256, "consumer identity " + label)
        print("compiled", i, path, flush=True)
        if inherited and (prior / bridge.name / "bridge.json").is_file():
            candidate = prior / bridge.name
            record = json.loads((candidate / "bridge.json").read_bytes())
            if record.get("status") != "HOLD" and record.get("completed_native_calls") == 25:
                bridge = candidate
        if bridge.parent == d:
            command(label + "-bridge.log", "hia_word64_slot_bridge/run_word64_source_slot_bridge.py",
                    base + ["--consumer", str(consumer), "--consumer-report-sha256", digest(cr),
                            "--packer", manifest["slot_packer"]["folder"], "--packer-report-sha256",
                            args.packer_sha256, "--output", str(bridge)])
        br = bridge / "bridge.json"
        linked = json.loads(br.read_bytes())
        require(linked["completed_native_calls"] == 25 and digest(src) == source_hash, "bridge " + label)
        meta = {"source_sha256": source_hash, "consumer_folder": str(consumer),
                "consumer_report_sha256": digest(cr), "bridge_folder": str(bridge),
                "bridge_report_sha256": digest(br)}
        save(d / (label + "-pair.json"), meta)
        return meta

    failures, consumers = {}, {}
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = {pool.submit(item, i, path): path for i, path in enumerate(paths)}
        for future in as_completed(futures):
            path = futures[future]
            try:
                consumers[path] = future.result()
                print("bridged", len(consumers), path, flush=True)
            except Exception as exc:
                failures[path] = str(exc)
                print("failed", path, str(exc), flush=True)
    save(d / "selection.json", {"selected": len(consumers), "failures": failures})
    require(not failures and set(consumers) == set(paths), "incomplete package inputs")
    check()
    manifest["consumers"] = consumers
    location = d / "inputs.json"
    save(location, manifest)
    command("package.log", "hia_current_mcp_package/run_current_mcp_package.py",
            ["--compiler-root", str(root), "--manifest", str(location), "--manifest-sha256",
             digest(location), "--output", str(d / "package")])
    check()
    result = d / "package/package.json"
    print(json.loads(result.read_bytes())["status"], digest(result), flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--prior", type=Path, help="previous attempt with the same pins, rechecked by the packager")
    cli.add_argument("--jobs", type=int, default=2, choices=range(1, 9))
    for group in ("baseline", "generations", "object", "packer"):
        cli.add_argument("--" + group, type=Path, required=True)
        cli.add_argument("--" + group + "-sha256", required=True)
    run(cli.parse_args())
