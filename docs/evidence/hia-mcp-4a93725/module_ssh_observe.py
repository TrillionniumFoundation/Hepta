"""Observe an isolated M3 development Worker over a separately located Rust MCP.

This client uses the original service catalog and artifact protocol. The input
packet and controller config are private and must belong to an unused test root.
"""
import json
from pathlib import Path
import os
import sys
from hashlib import sha256
from time import monotonic_ns


def digest(data):
    return sha256(data).hexdigest()


def require(value, msg):
    if not value:
        raise ValueError(msg)


def wire(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode()


def distinct(rows):
    return len(set((x['observation_scope'], x['invocation']) for x in rows)) == len(rows)


def main():
    root = Path.cwd()
    os.umask(0o077)
    sys.path.insert(0, str(root / "client/tools"))
    from hia_agent_native_qualification import MCPStdio, Session, ToolClient

    packet_path, packet_pin, bin_pin = sys.argv[1:]
    binary = root / "fast-target/debug/hepta-runtime"
    raw = Path(packet_path).read_bytes()
    require(digest(raw) == packet_pin and digest(binary.read_bytes()) == bin_pin, "input identity")
    packet = json.loads(raw)
    stage = packet["stage"]
    require(stage in ("m3", "core", "json"), "stage")
    config = packet["config"]
    private = root / ("control4-" + stage)
    require(config["state_dir"] == str(private), "private namespace")
    private.mkdir(mode=0o700)
    output = root / ("result4-" + stage)
    output.mkdir(mode=0o700)
    cfg = output / "config.json"
    cfg.write_bytes(wire(config))
    journal = (output / "calls.jsonl").open("xb")

    def record(event):
        journal.write(wire(event) + b"\n")
        journal.flush()
        os.fsync(journal.fileno())

    def inventory():
        return {p.name: digest(p.read_bytes()) for p in (private / "jobs").glob("*.json")}

    def launch():
        return MCPStdio([str(binary), "mcp", "--runtime-config", str(cfg)], cwd=root)

    start = monotonic_ns()
    report = dict(stage=stage, packet_sha256=packet_pin, controller_sha256=bin_pin,
                  configuration_sha256=digest(cfg.read_bytes()), subjects={},
                  object_invocations=0, production=False)
    replay = []
    mcp = launch()
    try:
        catalog = root / 'client/docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json'
        require(digest(catalog.read_bytes()) == packet['pins']['catalog_sha256'], "catalog")
        client = ToolClient(mcp.call, journal=record, catalog_path=catalog)
        require(set(client.tools) <= {x["name"] for x in mcp.list_tools()}, "controller tools")
        for label in ("word", "complete"):
            ref = packet['subjects'][label]
            s = Session(client, prefix="private-m3-cross/" + stage + "/" + label)
            require(s.manifest['installation'] == packet['pins'], "installation")
            compiler = s.read_json(s.manifest['profile_manifests']['compiler'])
            backend = s.read_json(s.manifest['profile_manifests']['backend'])
            producer = compiler['producer']
            require(compiler['backend'] == "hia-selfhost" and producer == backend['producer']
                    and backend["output_kinds"] == ["object"]
                    and all(backend[k] is False for k in ("evaluate_supported", "adopt_supported",
                                                          "rollback_supported", "slot_status_supported",
                                                          "slot_invocation_supported")), "object authority")
            module = producer["module_installation"]
            require(module['scope']['generation'] == 3 and module['scope']['object_only_runtime'] is True
                    and module['scope']['execution_authority'] is False
                    and module['qualification'] == 'development', "generation")
            outer = module
            if stage in ("core", "json"):
                outer = producer["native_core_installation"]
                require(outer["module_installation"] == module and backend['native_core_admission'] is True,
                        "native Core composition")
            if stage == "json":
                require(producer["native_json_installation"]["native_core_installation"] == outer
                        and backend['native_raw_core_json_intake'] is True, "native JSON composition")
                outer = producer["native_json_installation"]
            require(outer["manifest_sha256"] == config["hia_worker"]["selfhost_compiler_sha256"],
                    "manifest")
            report.update(manifest_sha256=outer["manifest_sha256"], generation=3,
                          module_manifest_sha256=module["manifest_sha256"],
                          compiler_sha256=module["linked_image_sha256"])
            ctx = s.freeze(ref["workload"])
            budget = s.read_json(ctx["manifest"])["budget"]
            require(budget["max_total_wall_ms"] == 600000 and budget["max_native_wall_ms"] == 10000,
                    "original budgets")
            artifact = client.result("hia_artifact", s.arguments(context=False,
                artifact_profile=s.profiles["artifact"], source=dict(kind="path", path=ref["source"],
                expected_sha256=ref["core"], max_bytes=8 << 20)))["artifact"]
            imported = client.result("hia_candidate", s.arguments(change=dict(
                kind="import", format="core-json", source=artifact)))
            candidate = imported["candidate"]
            require(imported["core_admitted"] is True and imported["adopted"] is False
                    and candidate["sha256"] == artifact["sha256"] == ref["core"], "source")
            admitted = s.verify(candidate)
            require(len(admitted["checks"]) == 1 and admitted["checks"][0]["status"] == "proved",
                    "Core admission")
            args = s.arguments(candidate=candidate, backend_profile=s.backend, output_kind="object",
                               codegen={"kind": "canonical", "lowering_profile": s.profiles["lowering"]},
                               verification_receipts=[admitted["verification_receipt"]])
            answer = client.call("hia_emit", args)
            replay.append((args, answer))
            emitted = answer["result"]
            require(emitted["codegen_backend"] == "hia-selfhost" and all(emitted[k] is False for k in (
                "llvm_codegen_used", "external_assembler_used", "linker_used",
                "native_execution_observed", "adopted")), "self-hosted object")
            built = s.read_json(emitted["build_receipt"])
            data = s.read(emitted["native_artifact"])
            expect = ref["expected"]
            require(digest(data) == emitted["native_artifact"]["sha256"] == expect["sha256"]
                    and len(data) == expect["size"], "local/remote object comparison")
            encoded = s.encoding(candidate, emitted)
            require(len(encoded["checks"]) == 1 and encoded["checks"][0]["status"] == "proved",
                    "encoding")
            evidence = s.read_json(encoded["checks"][0]["evidence_artifact"])
            require(evidence["method"] == "complete_native_rederivation"
                    and evidence["bytes_equal"] is True and evidence["object_identity_equal"] is True,
                    "fresh derivation")
            receipts = [t["native_build"]["producer_receipt"] for t in (built, evidence)]
            for proof in receipts:
                require(proof["core_sha256"] == ref["core"]
                        and proof["compiler_wire_sha256"] == ref["wire"]
                        and proof["exports"] == ref["exports"] and proof["module_installation"] == module
                        and proof["artifact_sha256"] == digest(data) and proof["artifact_bytes"] == len(data)
                        and proof["capture"]["execution"] == "sealed-memfd-exec"
                        and proof["capture"]["leader_reaped"] is True
                        and proof["capture"]["returncode"] == 0, "native compiler evidence")
            info = dict(object_sha256=digest(data), object_bytes=len(data), core_sha256=ref["core"],
                        core_bytes=ref["size"], encoding_rederived=True, native_core=False, native_json=False)
            if stage in ("core", "json"):
                admission = s.read_json(admitted["checks"][0]["evidence_artifact"])
                require(admission["core_admission_owner"] == "HIA" and admission["core_sha256"] == ref["core"]
                        and distinct([r["native_core_admission"] for r in receipts]), "Core observations")
                info["native_core"] = True
                if stage == "json":
                    diagnostic = s.read_json(imported["diagnostics"])
                    calls = [r["raw_core_intake_observation"] for r in (diagnostic, admission, built)]
                    require(distinct(calls) and [x["caller_kind"] for x in calls] == [
                        "agent_candidate_import", "agent_program", "agent_program"], "JSON observations")
                    info["native_json"] = True
            (output / (label + ".o")).write_bytes(data)
            report["subjects"][label] = info
            (output / (label + "-evidence.json")).write_bytes(wire(dict(
                imported=imported, admitted=admitted, built=built, encoded=encoded, evidence=evidence)))
            print(label, info, flush=True)
    finally:
        mcp.close()
        journal.close()
    require(mcp.process.returncode == 0, "controller close")
    before = inventory()
    require(len(replay) == 2 and before, "missing original jobs")
    resumed = launch()
    try:
        for args, original in replay:
            require(resumed.call("hia_emit", args) == original and before == inventory(), "restart replay")
    finally:
        resumed.close()
    require(resumed.process.returncode == 0 and inventory() == before, "restart close")
    report.update(elapsed_ns=monotonic_ns() - start, original_calls=len(client.records),
                  retained_jobs=len(before), restart_equal=2, status="PASS")
    (output / "summary.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    print(stage, "PASS", len(client.records), len(before))


if __name__ == "__main__":
    main()
