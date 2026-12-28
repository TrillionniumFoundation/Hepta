"""Independently re-admit a physical 62-owner build using its original driver directory."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys

PROFILES = {
    "segments": ("f3b860dbf3ee16c0740b5863407c2db258c6f443a19901044e963c5b37dab3e1",
                 "15ad6d41c5c81d6e12b93dae158b33651989df0f24fe9bb2125ed3477faabbd1"),
    "records": ("bc0f21ceadb447565f3eb0a5230b222068bac9a375aa674c507442c3b37426d5",
                "e83520b33dfffa89cf71c63e4e35146618b84ed2ae9b49717c9a6b70b8ca9119"),
}
BASE = "bc4ce2574a3ffd38cf70c7e7082f54b9a0e10ee50cd68443c7e3ebf2546f2d45"
FRAMES = "9b439c24196da23c26345862f08dfd267b7ec5e0b75da52d232f264569dbee5a"
RECORDS = "886545e581e276974b43d3d5130baf9a75bc9bfc7072e6ae250de14c408b9695"


def sha(raw):
    return sha256(raw).hexdigest()


def pin(p):
    return sha(p.read_bytes())


def read(p, expected):
    raw = p.read_bytes()
    if sha(raw) != expected:
        raise ValueError("receipt digest " + p.name)
    return json.loads(raw)


def require(condition, why):
    if not condition:
        raise ValueError(why)


def audit(a):
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use python -IB")
    root, work, path = a.root, a.build, a.drivers
    require(all(v == v.resolve() and v.is_absolute() for v in (root, work, path, a.output))
            and all(v not in a.output.parents for v in (root, work, path)), "separate canonical directories")
    old = read(a.reference, BASE)
    prior = read(path / "hia_workspace_writer/results.json", FRAMES)
    updated = a.profile == "records"
    records = read(a.records, RECORDS) if updated else None
    writer, owner = PROFILES[a.profile]

    def verify():
        def git(*args):
            return subprocess.check_output(["git", "--no-replace-objects", *args], cwd=root, text=True).strip()
        require(git("rev-parse", "HEAD") == old["source_commit"] and
                git("rev-parse", "HEAD^{tree}") == old["source_tree"] and not git("status", "--porcelain"), "checkout")
        require(pin(path / "hia_workspace_writer/package.py") == writer and
                pin(path / "hia_word64_consumers/run_word64_consumer.py") == owner, "build inputs")
        # Check admission implementations against the original clean checkout
        # before loading the module in its actual physical directory.
        for key in ("hia_current_mcp_package", "hia_current_g3_consumers",
                    "hia_word64_consumers", "hia_word64_slot_bridge"):
            expected = {p.name:pin(p) for p in (root/"experiments"/key).glob("*.py")}
            if key == "hia_word64_consumers":
                expected["run_word64_consumer.py"] = owner
            require(expected and {p.name:pin(p) for p in (path/key).glob("*.py")} == expected, "admission sources")
        require(pin(work / "build.json") == a.build_sha256, "build changed")
    verify()
    build = read(work / "build.json", a.build_sha256)
    manifest = work / "manifest.json"
    value = read(manifest, build["manifest"])
    require(build["driver"] == writer and not build["failures"] and build["services_executed"] == 0
            and build["head"] == old["source_commit"] and build["source_tree"] == old["source_tree"]
            and build["consumers"] == value["consumers"] and len(value["consumers"]) == 62
            and value["consumers"].keys() == old["sources"].keys(), "complete roster")
    folder = work / "products"
    package = read(folder/"package.json", build["package_sha256"])
    require(package["status"] == build["status"] == "CURRENT_MCP_THREE_NATIVE_ELFS_ASSEMBLED_UNEXECUTED",
            "package incomplete")
    rows = {}
    for source, spec in sorted(value["consumers"].items()):
        name = Path(source).stem
        ref = old["sources"][source]
        frame = prior["rows"][name]
        cx, bx = Path(spec["consumer_folder"]), Path(spec["bridge_folder"])
        require(cx == work/name and bx == work/(name+"-bridge"), "retained locations")
        consumer = read(cx/"report.json", spec["consumer_report_sha256"])
        bridge = read(bx/"bridge.json", spec["bridge_report_sha256"])
        stream = consumer["native_workspace"]
        require(pin(root/source) == spec["source_sha256"] == ref["source_sha256"] == frame["source"]
                and consumer["completed_native_calls"] == 10 and bridge["completed_native_calls"] == 25
                and consumer["linked_image_sha256"] == ref["compiler_image_sha256"]
                and bridge["image_sha256"] == ref["classic_sha256"] and bridge["image_bytes"] == ref["classic_bytes"]
                and pin(cx/"workspace.json") == frame["workspace"] and pin(cx/"partition.json") == frame["facts"]
                and stream["reference_equal"] is True and stream["planner"] == prior["planner"]
                and stream["writer"] == prior["writer"] and stream["graph_sha256"] == frame["plan"]
                and stream["segment_sha256"] == frame["stream"] and stream["segments"] == frame["segments"]
                and stream["bytes"] == frame["size"] and ("native_records" in consumer) == updated, "owner " + name)
        if updated:
            log = consumer["native_records"]
            record = records["rows"][name]
            require(log["reader"] == records["reader"] and log["records"] == records["batch"]
                    and log["independent_reference_equal"] is True and record["workspace"] == frame["workspace"]
                    and sha(json.dumps(log["batches"], separators=(",", ":")).encode()) == record["batch_sha256"],
                    "HIA function batch " + name)
        rows[name] = [spec["consumer_report_sha256"], spec["bridge_report_sha256"]]
    print("Original consumer and bridge observations compared", len(rows), flush=True)
    entry = path / "hia_current_mcp_package/run_current_mcp_package.py"
    native = runpy.run_path(str(entry))["admission_module"]()
    current = native.current()
    a.output.mkdir(mode=0o700)
    current.bootstrap(root, a.output)
    context = current.CurrentG3(root, Path(value["baseline"]["folder"]), value["baseline"]["report_sha256"],
                                Path(value["generations"]["folder"]), value["generations"]["report_sha256"], a.output)
    images, metadata, captures = native.admit_package(context, folder, build["package_sha256"],
                                                      manifest, build["manifest"])
    require(metadata["products"] == old["admission"]["products"] and metadata["complete_native_call_count"] == 35
            and metadata["all_62_complete_sources_admitted"] is True and set(images) == {"bridge", "audit", "service"},
            "new native admission")
    for k, raw in images.items():
        item = package["products"][k]
        require(sha(raw) == item["sha256"] == old["families"][k]["sha256"]
                and item["ELF_executed"] is False and (folder/item["file"]).read_bytes() == raw, "ELF " + k)
    for captured in captures:
        captured.recheck()
    verify()
    result = dict(profile=a.profile, driver=writer, consumer=owner, base=BASE, frames=FRAMES,
                  records=RECORDS if updated else None, script=pin(Path(__file__)), rows=rows,
                  admission=metadata, build=a.build_sha256, calls=[620, 1550, 35])
    output = a.output/"comparison.json"
    output.write_text(json.dumps(result, sort_keys=True, indent=2)+"\n")
    print("WORKSPACE_READMISSION_PASS", pin(output), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", required=True, choices=PROFILES)
    parser.add_argument("--build-sha256", required=True)
    for key in ("root", "build", "drivers", "output", "reference", "records"):
        parser.add_argument("--"+key, type=Path, required=True)
    audit(parser.parse_args())
