"""Compare the original cold release and the independently selected HIA v3 build."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path


def require(value, message):
    if not value:
        raise ValueError("paired encoder qualification: " + message)


def pin(path):
    require(path.is_file() and path.resolve(strict=True) == path, "expected ordinary evidence")
    return sha256(path.read_bytes()).hexdigest()


def check_reports(ordinary, selected, head, builder):
    """Omit per-run timing and observations whose contents include process-local details."""
    profiles = ["borrowed-word-loaded-execution-v1", "borrowed-ranges-loaded-execution-v1"]
    identity = ("source_checkout", "compiler_sha256", "cold_report_sha256", "source_manifest_sha256",
                "encoding_manifest_sha256", "worker_source")
    for report in (ordinary, selected):
        require(report["schema"] == "hepta.hia.machine-encoding-release-qualification.v2"
                and report["status"] == "PASS" and report["source_stable"] is True
                and report["same_native_images_after_selection_and_rollback"] is True
                and report["source_checkout"]["head"] == head
                and report["worker_source"] == "current-cold-source-checkout"
                and all(report[key] is False for key in
                        ("runtime_mcp_qualified", "whole_toolchain_native", "system_default_changed")), "scope")
        require(report["worker_calls"] == 180 and report["actual_owned_children"] == 24
                and report["borrowed_solver_replays"] == 100, "execution totals")
        stages = report["stages"]
        require([(s["operation"], s["sequence"]) for s in stages] ==
                [("activate", 1), ("activate", 2), ("rollback", 3)]
                and stages[0]["release_sha256"] == stages[2]["release_sha256"] != stages[1]["release_sha256"],
                "release order")
        require(all([c["case"] for c in s["cases"]] == ["repeated", "depth4"] for s in stages)
                and all(c["complete"] is True for s in stages for c in s["cases"]), "scalar profiles")
        require([x["execution_profile"] for x in stages[1]["borrowed"]] == profiles
                and all(x["complete"] is True and x["durable_lease_reopened"] is True
                        and x["fresh_solver_replays"] == 50 for x in stages[1]["borrowed"])
                and "borrowed" not in stages[0] and "borrowed" not in stages[2], "borrowed profiles")
    require("native_build_readback" not in ordinary, "ordinary build shadowed by selection")
    proof = selected["native_build_readback"]
    require(proof["schema"] == "hepta.hia.encoder-release-readback.v1"
            and proof["source_builder_manifest_sha256"] == builder
            and {k: v["commands"] for k, v in proof["tools"].items()} == {"installer": 7, "selector": 9},
            "selected packers")
    require(all(ordinary[k] == selected[k] for k in identity), "cold or checkout identity")
    a, b = (deepcopy(report["stages"]) for report in (ordinary, selected))
    for stages in (a, b):
        for stage in stages:
            for row in stage["cases"]:
                del row["report_sha256"]
        for row in stages[1]["borrowed"]:
            del row["child_wall_ns"], row["ordered_worker_stdout_digest_list_sha256"]
    require(json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False),
            "proofs, artifacts or lifecycle changed")


def check_writer(one, two, builder, files):
    from tools.hia_encoder_package import WRITER, SCHEMA, SOURCE, profiles
    require("native_package_writer" not in one and "native_package_writer" in two, "writer selection")
    proof = two["native_package_writer"]
    pins = [sha256(raw).hexdigest() for _, raw in profiles(two["source_manifest_sha256"],
                                                          files["encoder/manifest.json"])]
    require(proof["schema"] == SCHEMA and proof["host_pack_fallback"] is False
            and proof["executable_sha256"] == WRITER
            and proof["source_sha256"] == pin(Path(__file__).resolve().parents[1] / SOURCE)
            and proof["source_builder_manifest_sha256"] == builder
            and type(proof["commands"]) is int and proof["commands"] == 9
            and proof["host_profile_fallback"] is False and proof["profiles"] == pins
            and type(proof["source_envelope_commands"]) is int and proof["source_envelope_commands"] == 2
            and proof["packages"] == [files[f"package-{i}.hiapack"] for i in (0, 1)],
            "native encoder package identity")


def compare(ordinary, selected, head, builder, ordinary_pin):
    ordinary, selected = Path(ordinary).resolve(strict=True), Path(selected).resolve(strict=True)
    require(ordinary != selected and pin(ordinary / "report.json") == ordinary_pin, "reference changed")
    one, two = (json.loads((path / "report.json").read_bytes()) for path in (ordinary, selected))
    check_reports(one, two, head, builder)
    files = {}
    for member in ("encoder/manifest.json", "encoder/machine-encoding.image.bin", "installer/hia-release",
                   "selector/hia-select", "package-0.hiapack", "package-1.hiapack"):
        left, right = ordinary / member, selected / member
        require(not left.samefile(right) and pin(left) == pin(right)
                and left.read_bytes() == right.read_bytes(), "distinct matching " + member)
        files[member] = pin(right)
    for root, report in ((ordinary, one), (selected, two)):
        require(set(report["build_records"]) == {"encoder", "installer", "selector"}
                and all(pin(root / role / "build.json") == digest
                        for role, digest in report["build_records"].items()), "build records changed")
    proof = two["native_build_readback"]
    require(files["encoder/manifest.json"] == two["encoding_manifest_sha256"]
            and files["encoder/machine-encoding.image.bin"] == proof["encoder_image_sha256"]
            and files["installer/hia-release"] == proof["tools"]["installer"]["executable_sha256"]
            and files["selector/hia-select"] == proof["tools"]["selector"]["executable_sha256"]
            and all(files[f"package-{i}.hiapack"] == two["stages"][i]["release_sha256"] for i in (0, 1)),
            "unbound products")
    check_writer(one, two, builder, files)
    receipt = selected / "packages/receipt.json"
    require(pin(receipt) == two["native_package_writer"]["receipt_sha256"], "package receipt")
    require(pin(ordinary / "report.json") == ordinary_pin, "reference changed during verification")
    return dict(schema="hepta.hia.paired-encoder-release.v3", head=head, status="PASS",
                reports=[ordinary_pin, pin(selected / "report.json")], products=files,
                native_build_readback=proof, native_package_writer=two["native_package_writer"],
                worker_calls=360, actual_owned_children=48,
                borrowed_solver_replays=200, system_default_changed=False, whole_toolchain_native=False)
