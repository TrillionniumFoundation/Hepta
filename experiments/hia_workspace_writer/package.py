"""Package MCP roles produced with HIA planning and HIA serialization."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
DRIVERS = HERE.parent
BUILD = DRIVERS / "hia_mcp_native_rebuild/build.py"
PINS = {
    "hia_mcp_native_rebuild/build.py": "93f6f52a462e635e7deb0fbc21cb5c2ad0c89fa7170a9451b33b0d2c38d2bcae",
    "hia_word64_consumers/run_word64_consumer.py": "e83520b33dfffa89cf71c63e4e35146618b84ed2ae9b49717c9a6b70b8ca9119",
    "hia_workspace_writer/writer.py": "ab89cab998419425538e8492749534d10631e97f81b52cfb5e134086c8665a5d",
    "hia_workspace_writer/results.json": "9b439c24196da23c26345862f08dfd267b7ec5e0b75da52d232f264569dbee5a",
}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use python3 -IB")
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "planner", "writer", "output", "reference"):
        parser.add_argument("--" + key, type=Path, required=True)
    for key in ("baseline", "generations", "object", "slot-packer"):
        parser.add_argument("--" + key, type=Path, required=True)
        parser.add_argument("--" + key + "-sha256", required=True)
    parser.add_argument("--reader", type=Path)
    parser.add_argument("--records", type=Path)
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    need((args.reader is None) == (args.records is None), "paired reader and record writer required")
    frontend = [] if args.reader is None else ["--native-reader", args.reader, "--native-records", args.records]
    def verify():
        need(all(pin(DRIVERS / name) == digest for name, digest in PINS.items()), "changed driver")
        need(pin(args.reference) == "bc4ce2574a3ffd38cf70c7e7082f54b9a0e10ee50cd68443c7e3ebf2546f2d45",
             "historic package")
    verify()
    build = runpy.run_path(str(BUILD))
    reference = json.loads(args.reference.read_bytes())
    observations = json.loads((HERE / "results.json").read_bytes())
    root, work = build["canonical"](args.root), args.output
    need(work.is_absolute() and work.resolve() == work and root not in work.parents
         and DRIVERS not in work.parents and 1 <= args.jobs <= 8, "external destination and worker bound")
    head = reference["source_commit"]
    need(build["capture"](root, head) == reference["source_tree"], "checkout")
    roster = build["domain"](root)
    need({k: v["source_sha256"] for k, v in reference["sources"].items()} == roster, "source roster")
    context = {"schema": "hepta.audit.current-mcp-package-inputs.v1", "source_root": str(root)}
    for key in ("baseline", "generations", "object", "slot_packer"):
        folder = build["canonical"](getattr(args, key))
        need(folder not in work.parents, "separate output")
        context[key] = build["predecessor"](folder, "chain.json" if key in ("baseline", "generations")
                                            else "report.json", getattr(args, key + "_sha256"))
    work.mkdir(mode=0o700)
    common = []
    for key in ("baseline", "generations"):
        common.extend(["--"+key, context[key]["folder"], "--"+key+"-report-sha256", context[key]["report_sha256"]])

    def command(script, flags, destination):
        program = DRIVERS / script
        with (work / (destination.name+".log")).open("xb") as stream:
            subprocess.run([sys.executable, "-I", "-B", program, "--compiler-root", root,
                            *flags, "--output", destination], cwd=root, stdout=stream,
                           stderr=subprocess.STDOUT, check=True)

    def role(path):
        name = Path(path).stem
        target = work / name
        bridge = work / (name+"-bridge")
        original, observed = reference["sources"][path], observations["rows"][name]
        command("hia_word64_consumers/run_word64_consumer.py", [*common, "--object", args.object,
                "--object-report-sha256", args.object_sha256, "--source", root / path,
                "--source-sha256", roster[path], "--namespace", name, "--parts", "4",
                "--native-planner", args.planner, "--native-writer", args.writer, *frontend], target)
        first, record = build["identity"](target, "report.json",
                                          "CURRENT_G3_WORD64_COMPLETE_CONSUMER_COMPILED_UNEXECUTED", 10)
        if frontend:
            log = record["native_records"]
            need(log["independent_reference_equal"] is True and len(log["batches"]) > 0
                 and log["reader"] == "5991f1fedfa9c249f2812dcde5be0ac75b6a5c11e2143e86e6a2779c3ea47631"
                 and log["records"] == "918a9ce4b2201fa618a305a0c7bb58620e78b4fa5c8a549a2c6b1f22da54e135",
                 "incomplete native function records")
        evidence = record["native_workspace"]
        need(evidence["writer"] == observations["writer"] and evidence["planner"] == observations["planner"]
             and evidence["segment_sha256"] == observed["stream"] and evidence["graph_sha256"] == observed["plan"]
             and evidence["reference_equal"] is True and evidence["segments"] == observed["segments"]
             and record["linked_image_sha256"] == original["compiler_image_sha256"]
             and pin(target / "workspace.json") == observed["workspace"]
             and pin(target / "partition.json") == observed["facts"], "workspace or compiled result " + name)
        command("hia_word64_slot_bridge/run_word64_source_slot_bridge.py", [*common, "--consumer", target,
                "--consumer-report-sha256", first, "--packer", args.slot_packer,
                "--packer-report-sha256", args.slot_packer_sha256], bridge)
        second, wrapped = build["identity"](bridge, "bridge.json",
                                           "CURRENT_G3_WORD64_HIA_BRIDGED_CONSUMER_UNEXECUTED", 25)
        need(wrapped["image_sha256"] == original["classic_sha256"]
             and wrapped["image_bytes"] == original["classic_bytes"]
             and pin(target / "report.json") == first, "changed bridge output " + name)
        return dict(source_sha256=roster[path], consumer_folder=str(target), consumer_report_sha256=first,
                    bridge_folder=str(bridge), bridge_report_sha256=second)

    report = dict(status="HOLD", head=head, source_tree=reference["source_tree"], driver=pin(Path(__file__)),
                  failures={}, consumers={}, services_executed=0)
    try:
        with ThreadPoolExecutor(args.jobs) as pool:
            tasks = {pool.submit(role, k): k for k in sorted(roster, key=lambda k: -(root/k).stat().st_size)}
            for task in as_completed(tasks):
                path = tasks[task]
                try:
                    row = task.result()
                    report["consumers"][path] = row
                    build["write"](work / (Path(path).stem+".receipt.json"), row)
                    print("verified", len(report["consumers"]), path, flush=True)
                except Exception as error:
                    report["failures"][path] = str(error)
                    print("HOLD", path, str(error), flush=True)
        need(not report["failures"] and set(report["consumers"]) == set(roster), "complete role set required")
        manifest = work / "manifest.json"
        report["manifest"] = build["write"](manifest, dict(context, consumers=report["consumers"]))
        products = work / "products"
        command("hia_current_mcp_package/run_current_mcp_package.py",
                ["--manifest", manifest, "--manifest-sha256", report["manifest"]], products)
        package = json.loads((products / "package.json").read_bytes())
        need(package["status"] == "CURRENT_MCP_THREE_NATIVE_ELFS_ASSEMBLED_UNEXECUTED"
             and set(package["products"]) == {"bridge", "audit", "service"}, "native package")
        for key, row in package["products"].items():
            new = products / row["file"]
            old = reference["families"][key]
            need(pin(new) == row["sha256"] == old["sha256"] and new.stat().st_size == old["bytes"]
                 and row["complete_native_call_count"] == old["complete_native_call_count"]
                 and row["ELF_executed"] is False, "packer result " + key)
        verify()
        need(build["capture"](root, head) == reference["source_tree"] and build["domain"](root) == roster,
             "source drift")
        report.update(status=package["status"], package_sha256=pin(products / "package.json"))
    finally:
        print(report["status"], build["write"](work / "build.json", report), flush=True)


if __name__ == "__main__":
    main()
