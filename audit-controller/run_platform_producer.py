"""One new target batch, 11 raw-artifact objects, original 180+3 owner.

No target execution, assembler, linker, hosted object writer or SMT solver is
called. This is the real Hepta one-request worker, not Rust MCP/SSH qualification.
A successful JSON file is accepted only with this original parent's exit0 and
the complete external h/GitHub process terminal and stdout SHA.
"""
import argparse
from pathlib import Path
import sys
import time
import traceback
from platform_producer_common import *


class Worker:
    def __init__(self, source, output, spec, inputs, target, deadline):
        self.source, self.output, self.spec = source, output, spec
        self.target, self.deadline = target, deadline
        self.owners = inputs["owners"]
        self.installation = inputs["installations"][target]["pins"]
        self.profile = profile_digest(self.owners, target, self.installation)
        self.state = output / "state"
        self.streams = new_directory(output / "worker-streams")
        self.tmp = new_directory(output / "worker-tmp")
        self.calls, self.stream_bytes = [], 0
        self.last = None

    def command(self, request=None):
        from hepta.clang_capture import run_bounded, CaptureRejected
        check_deadline(self.deadline)
        require(len(self.calls) < 512, "bounded one-request worker call inventory")
        arguments = ["--installation-manifest"] if request is None else [
            "--state-root", str(self.state), "--request-json-stdin",
            "--expected-worker-sha256", self.installation["worker_sha256"],
            "--expected-backend-sha256", self.installation["backend_sha256"],
            "--expected-catalog-sha256", self.installation["catalog_sha256"]]
        argv = [self.spec["python"]["argv_path"], "-B", "-m", "hepta.hia_agent_worker",
                *arguments, *flags(self.owners, self.target)]
        sequence = len(self.calls)
        directory = new_directory(self.streams / ("%04d" % sequence))
        from hepta.hia_agent_store import wire as request_wire
        request_raw = b"" if request is None else request_wire(request)
        intent = {"sequence": sequence, "argv": argv, "cwd": self.source["root"],
                  "env": clean_env(self.tmp), "request_sha256": None if request is None
                  else request["request_sha256"], "stdin": save(directory / "stdin.bin", request_raw),
                  "original_worker_command_seconds": 20, "whole_original_deadline_ns": self.deadline}
        save_json(directory / "intent.json", intent)
        effective = min(20.0, (self.deadline - time.monotonic_ns()) / 1e9 - 3.0)
        require(effective > 0, "no remaining original worker/cleanup reservation")
        outcome = {**intent, "effective_command_seconds": effective, "status": "UNKNOWN",
                   "returncode": None, "stdout_available": False, "stderr_available": False}
        stdout = stderr = b""
        error = None
        try:
            result = run_bounded(argv, cwd=self.source["root"],
                input_text=request_raw.decode("utf-8"), timeout=effective,
                stdout_limit=8 << 20, stderr_limit=1 << 20, stdin_limit=8 << 20,
                env=clean_env(self.tmp))
            require(type(result.raw_stdout) is bytes and type(result.raw_stderr) is bytes,
                    "actual raw worker streams are required; normalized text is insufficient")
            stdout, stderr = result.raw_stdout, result.raw_stderr
            outcome.update(status="RETURNED", returncode=result.returncode,
                stdout_available=True, stderr_available=True,
                stdout_total_bytes=len(stdout), stderr_total_bytes=len(stderr))
        except CaptureRejected as exc:
            error = exc
            outcome.update(status="CAPTURE_REJECTED", error_code=exc.code,
                           error=str(exc), capture_error=exc.capture_error)
            if exc.capture is not None:
                stdout, stderr = exc.capture.stdout, exc.capture.stderr
                outcome.update(returncode=exc.capture.returncode,
                    stdout_available=True, stderr_available=True,
                    stdout_total_bytes=exc.capture.stdout_total_bytes,
                    stderr_total_bytes=exc.capture.stderr_total_bytes)
        except BaseException as exc:
            error = exc
            outcome.update(error_type=type(exc).__name__, error=str(exc))
        finally:
            # Prefixes on rejection are retained as prefixes, never as complete
            # streams. No retry, concatenation or substitute CompletedProcess.
            outcome["stdout"] = save(directory / "stdout.bin", stdout)
            outcome["stderr"] = save(directory / "stderr.bin", stderr)
            self.stream_bytes += len(stdout) + len(stderr)
            outcome["streams_complete"] = (
                outcome["status"] == "RETURNED"
                and outcome.get("stdout_total_bytes") == len(stdout)
                and outcome.get("stderr_total_bytes") == len(stderr))
            save_json(directory / "outcome.json", outcome)
            self.calls.append(outcome)
            self.last = {"request": request_raw, "stdout": stdout, "stderr": stderr,
                         "outcome": outcome}
        if error is not None:
            raise error
        require(self.stream_bytes <= 32 << 20, "batch raw worker streams exceed bound")
        require(type(outcome["returncode"]) is int and outcome["returncode"] == 0
                and not stderr and outcome["streams_complete"], "original worker did not complete cleanly")
        check_deadline(self.deadline)
        return document(stdout)

    def call(self, tool, arguments):
        require(tool in ALLOWED_CALLS, "no execution/activation or unrelated tool")
        if tool == "hia_verify":
            require(arguments.get("subject") == {"kind": "core"}
                    and arguments.get("claims") == ["core_admission"], "Core admission only")
        if tool == "hia_emit":
            require(arguments.get("output_kind") == "object"
                    and arguments.get("codegen", {}).get("kind") == "canonical",
                    "canonical object emission only")
        from hepta.hia_agent_store import wire as request_wire
        request = {"schema": "hia-agent-worker-request-v1", "tool": tool,
            "arguments": arguments, "profile_sha256": self.profile,
            "catalog_sha256": self.installation["catalog_sha256"]}
        request["request_sha256"] = sha256(request_wire(request)).hexdigest()
        report = self.command(request)
        require(type(report) is dict and report.get("schema") == "hia-agent-worker-report-v1"
                and report.get("complete") is True and all(report.get(key) == request[key]
                    for key in ("tool", "request_sha256", "profile_sha256", "catalog_sha256"))
                and all(report.get(key) == value for key, value in self.installation.items())
                and "native_helpers_sha256" not in report, "original correlated worker report")
        return report["response"]


def child(args):
    output = private_directory(args.output)
    directory = Path(__file__).resolve().parent
    binding, _ = load_binding(args.binding, args.binding_sha256, directory, args.methods_sha256)
    preparation_ok(args.binding, args.binding_sha256, args.preparation_sha256)
    request_path = output / "process-owner.json.request.json"
    owner_request_raw, _ = read_file(request_path, 1 << 20)
    original = document(owner_request_raw)
    require(original["implementation_sha256"] == OWNER_SHA
            and original["qualification_seconds"] == 180 and original["cleanup_seconds"] == 3
            and original["deadline_ns"] - original["started_ns"] == 180_000_000_000
            and original["command"] == [binding["spec"]["python"]["argv_path"], "-B",
                str(directory / "run_platform_producer.py"), "--child",
                "--binding", str(args.binding), "--binding-sha256", args.binding_sha256,
                "--preparation-sha256", args.preparation_sha256,
                "--methods-sha256", args.methods_sha256, "--target", args.target,
                "--output", str(output)],
            "this exact child must belong to the original request/deadline")
    deadline = original["deadline_ns"]
    result = {"schema": "hepta.audit.six-owner-platform-worker-batch.v1",
              "status": "FAIL", "target": args.target, "binding_sha256": args.binding_sha256,
              "objects": 0, "target_native_calls": 0, "solver_calls": 0,
              "hosted_object_emitter_calls": 0, "producer_kind": "actual-one-request-worker",
              "not_Rust_MCP_or_SSH_qualification": True, "subjects": []}
    worker = None
    try:
        before, source, inputs = snapshot(binding["spec"], directory, args.methods_sha256, deadline)
        require(before == binding["snapshot"], "pre-dispatch source/tool/input/method custody changed")
        result["before"] = save_json(output / "before.json", before)
        from tools.qualify_hia_macos_arm64_scalar import fixtures, fixture_files
        from tools.hia_agent_native_qualification import ToolClient, Session
        from hepta.hia_arm64_scalar_core_json_native import validate_retained_json_intake
        from hepta.hia_arm64_scalar_core_native import validate_retained_core_admission
        workload, original_fixtures = fixtures(), fixture_files()
        require(len(workload) == 11 and len(original_fixtures) == 22
                and sum(len(item["cases"]) for item in workload) == 868,
                "official unchanged eleven fixtures/868 scalar oracle")
        subjects = new_directory(output / "subjects")
        details = new_directory(output / "details")
        worker = Worker(source, output, binding["spec"], inputs, args.target, deadline)
        require(worker.command() == worker.installation, "current actual query differs from original pins")
        r = reader(directory)
        checker = r.RetainedScalarSubjects.__new__(r.RetainedScalarSubjects)
        checker._objects = {}
        # The constructor-only guard is already enforced by activate_source.
        # This per-row pure validator never constructs a selected native owner.
        producer_source = {"commit": COMMIT, "tree": TREE, "files": FILES,
            "bytes": SOURCE_BYTES, "source_snapshot_sha256": inputs["source_pins"]["source_snapshot_sha256"]}
        for ordinal, fixture in enumerate(workload):
            check_deadline(deadline)
            name = fixture["name"]
            detail = new_directory(details / ("%02d-" % ordinal + name))
            journal = new_directory(detail / "tool-journal")
            def retain_journal(item):
                save_json(journal / ("%04d-%s.json" % (item["sequence"], item["phase"])), item)
            client = ToolClient(worker.call,
                catalog_path=Path(source["root"]) / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json",
                validate=True, journal=retain_journal)
            require(len(client.tools) == 11 and ALLOWED_CALLS <= set(client.tools),
                    "all eleven actual caller schemas must remain installed")
            session = Session(client, prefix="platform048/" + LABELS[TARGETS.index(args.target)] +
                              "/" + name)
            require(session.catalog_sha256 == worker.installation["catalog_sha256"],
                    "actual discovery catalog differs")
            # This context carries the same finite per-function test inputs.
            # No evaluate request is issued and no performance claim is made.
            finite_workload = {"schema": "hepta.hia.agent.workload.v1", "cases": [
                {"function": name, "arguments": case["arguments"],
                 "expected": {"status": "returned", "values": [case["expected"]]}}
                for case in fixture["cases"]], "warmup_iterations": 0, "repetitions": 1}
            objective = {"schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
                "required_claims": ["core_admission"], "allow_unchanged": True,
                "min_improvement_ratio": 0.0}
            session.freeze(finite_workload, objective=objective, budget={"max_total_wall_ms": 60000})
            raw = original_fixtures[name + ".core.json"]
            cases = original_fixtures[name + ".cases.json"]
            original_artifact = session.artifact(raw.decode("utf-8"))
            require(original_artifact["sha256"] == sha256(raw).hexdigest(),
                    "raw artifact bytes were transformed before import")
            imported_result = client.result("hia_candidate", session.arguments(change={
                "kind": "import", "format": "core-json", "source": original_artifact}))
            import_original = dict(worker.last)
            candidate = imported_result["candidate"]
            imported_raw = session.read(imported_result["diagnostics"])
            canonical = session.read(candidate)
            admitted = session.verify(candidate)
            require(admitted.get("hosted_scalar_object_owner_profile") == PROFILE
                    and admitted.get("target_triple") == args.target
                    and "hosted_scalar_object_proof_profile" not in admitted
                    and [item["claim"] for item in admitted["checks"]] == ["core_admission"]
                    and [item["status"] for item in admitted["checks"]] == ["proved"]
                    and all(item.get("global_safety_proved") is False
                        and item.get("execution_authority_granted") is False
                        for item in admitted["checks"]), "actual finite HIA Core admission")
            admission_raw = session.read(admitted["checks"][0]["evidence_artifact"])
            admission = document(admission_raw)
            require(admission["core_admission_owner"] == "HIA", "actual native Core owner evidence")
            validate_retained_core_admission(admission["core_admission_observation"], canonical, inputs["owners"])
            validate_retained_json_intake(admission["raw_core_intake_observation"],
                                         canonical, canonical, candidate, inputs["owners"])
            save(detail / "admission-evidence.original.json", admission_raw)
            save(detail / "verification-receipt.original.json",
                 session.read(admitted["verification_receipt"]))
            args_emit = session.arguments(candidate=candidate, backend_profile=session.backend,
                output_kind="object",
                codegen={"kind": "canonical", "lowering_profile": session.profiles["lowering"]},
                verification_receipts=[admitted["verification_receipt"]])
            emitted = client.result("hia_emit", args_emit)
            emit_original = dict(worker.last)
            obj = session.read(emitted["native_artifact"])
            build_raw = session.read(emitted["build_receipt"])
            prefix = LABELS[TARGETS.index(args.target)] + "/" + name
            row = {"name": name, "target": args.target}
            for field, suffix, data in (
                ("raw_core", "raw.core.json", raw), ("cases", "cases.json", cases),
                ("canonical_core", "canonical.core.json", canonical),
                ("object", "object.o", obj), ("import_diagnostics", "import-diagnostics.json", imported_raw),
                ("import_request", "import-request.json", import_original["request"]),
                ("import_report", "import-report.json", import_original["stdout"]),
                ("build_receipt", "build-receipt.json", build_raw),
                ("worker_request", "emit-request.json", emit_original["request"]),
                ("worker_report", "emit-report.json", emit_original["stdout"])):
                row[field] = save_relative(subjects, prefix + "/" + suffix, data)
            checker._check_record(row, fixture, raw, canonical, obj, build_raw, document(build_raw),
                document(emit_original["request"]), document(emit_original["stdout"]),
                imported_raw, document(imported_raw), document(import_original["request"]),
                document(import_original["stdout"]), inputs["owners"], producer_source)
            save_json(detail / "tool-calls.json", client.records)
            save_json(detail / "retained-record.json", row)
            result["subjects"].append(row)
            result["objects"] = len(result["subjects"])
            save_json(output / ("progress-%02d.json" % ordinal), {
                **result, "status": "PARTIAL_NOT_QUALIFIED"})
        expected = [(item["name"], args.target) for item in workload]
        require([(item["name"], item["target"]) for item in result["subjects"]] == expected
                and len(result["subjects"]) == 11, "complete target fixture order")
        # No result changes to PASS until fresh source, input and all six image
        # custody observations have succeeded inside the original 180 seconds.
        after, _, _ = snapshot(binding["spec"], directory, args.methods_sha256, deadline)
        result["after"] = save_json(output / "after.json", after)
        require(after == before, "source/input/tool/method custody changed during original batch")
        check_deadline(deadline)
        result.update(status="PASS", source_tree=TREE, source_files=FILES, source_bytes=SOURCE_BYTES,
            source_manifest_sha256=source["map_observation"]["sha256"],
            owner_binding=inputs["owners"], installation=worker.installation,
            profile_sha256=worker.profile,
            subject_records_sha256=sha256(wire(result["subjects"])).hexdigest(),
            source_and_inputs_stable=True, packet_independent_refinement_proved=False,
            history_continuous_custody_proved=False)
    except BaseException as exc:
        result["error"] = {"type": type(exc).__name__, "message": str(exc),
                           "traceback": traceback.format_exc()}
    finally:
        result["finished_monotonic_ns"] = time.monotonic_ns()
        result["inside_original_deadline"] = result["finished_monotonic_ns"] < deadline
        if not result["inside_original_deadline"]:
            result["status"] = "FAIL"
        if worker is not None:
            result["worker_commands"] = save_json(output / "worker-commands.json", worker.calls)
            result["raw_worker_stream_bytes"] = worker.stream_bytes
        report = save_json(output / "worker-report.json", result)
    print(json.dumps({"status": result["status"], "target": args.target, "report": report},
                     sort_keys=True), flush=True)
    return 0 if result["status"] == "PASS" else 1


def validate_prior(args, binding_sha):
    if args.target == TARGETS[0]:
        require(args.prior is None and args.prior_sha256 is None, "Mac batch has no prior batch")
        return None
    require(args.prior is not None and digest(args.prior_sha256),
            "Android requires the exact original successful Mac summary")
    raw, observed = read_file(args.prior, 4 << 20)
    require(observed["sha256"] == args.prior_sha256, "Mac terminal summary SHA differs")
    prior = document(raw)
    require(prior.get("schema") == "hepta.audit.six-owner-platform-producer.v1"
            and prior.get("status") == "PASS" and prior.get("target") == TARGETS[0]
            and prior.get("binding_sha256") == binding_sha and prior.get("source_tree") == TREE
            and prior.get("objects") == 11 and prior.get("target_native_calls") == 0
            and prior.get("parent_publication_within_transport") is True,
            "only the original completed Mac batch permits Android")
    owned_raw, _ = exact_ref(prior["owned_result"], limit=4 << 20)
    owner_ok(document(owned_raw))
    require(sha256(owned_raw).hexdigest() == prior["owned_result_sha256"],
            "Mac original owner/summary binding")
    return observed


def verify_streams(output, report):
    commands_raw, commands_info = exact_ref(report["worker_commands"], limit=8 << 20)
    calls = document(commands_raw)
    require(type(calls) is list and 1 < len(calls) <= 512, "complete original worker command inventory")
    total, emits, imports = 0, 0, 0
    for number, item in enumerate(calls):
        require(item["sequence"] == number and item["status"] == "RETURNED"
                and type(item["returncode"]) is int and item["returncode"] == 0
                and item["streams_complete"] is True, "failed/unknown worker command")
        directory = output / "worker-streams" / ("%04d" % number)
        actual_raw, _ = read_file(directory / "outcome.json", 1 << 20)
        require(document(actual_raw) == item, "original per-command outcome differs")
        for key in ("stdin", "stdout", "stderr"):
            require(Path(item[key]["path"]).parent == directory, "original stream outside its command")
            raw, _ = exact_ref(item[key], limit=8 << 20 if key != "stderr" else 1 << 20)
            if key == "stderr":
                require(not raw, "original worker stderr is not empty")
            if key != "stdin":
                total += len(raw)
                require(item[key + "_total_bytes"] == len(raw), "truncated original stream")
            if key == "stdin" and raw:
                request = document(raw)
                require(request["tool"] in ALLOWED_CALLS, "unexpected worker tool in original inventory")
                emits += int(request["tool"] == "hia_emit")
                imports += int(request["tool"] == "hia_candidate")
        require(item["original_worker_command_seconds"] == 20
                and 0 < item["effective_command_seconds"] <= 20, "worker command budget differs")
    require(emits == imports == 11 and total == report["raw_worker_stream_bytes"]
            and total <= 32 << 20, "exact new emit/import call counts or raw stream bytes differ")
    return {"commands": commands_info, "calls": len(calls), "emit_calls": emits,
            "raw_import_calls": imports, "raw_stream_bytes": total, "streams_complete": True}


def parent(args):
    started = time.monotonic_ns()
    transport_deadline = started + TRANSPORT_SECONDS * 1_000_000_000
    require(sys.dont_write_bytecode and sys.platform == "linux", "original Linux -B entry required")
    reject_ambient()
    directory = Path(__file__).resolve().parent
    binding, binding_info = load_binding(args.binding, args.binding_sha256, directory, args.methods_sha256)
    prep = preparation_ok(args.binding, args.binding_sha256, args.preparation_sha256)
    prior = validate_prior(args, args.binding_sha256)
    output = ordinary_absolute(str(args.output))
    source_root = ordinary_absolute(binding["spec"]["source"]["root"])
    require(not output.is_relative_to(source_root) and not output.is_relative_to(directory),
            "original evidence outside source and methods")
    output = new_directory(output)
    tmp = new_directory(output / "tmp")
    result = {"schema": "hepta.audit.six-owner-platform-producer.v1", "status": "FAIL",
        "target": args.target, "binding_sha256": args.binding_sha256,
        "preparation": prep, "prior": prior, "source_commit": COMMIT, "source_tree": TREE,
        "objects": 0, "target_native_calls": 0, "solver_calls": 0,
        "qualification_seconds": 180, "cleanup_seconds": 3, "worker_command_seconds": 20,
        "outer_transport_seconds": 210, "parent_started_monotonic_ns": started,
        "standalone_summary_is_execution_authority": False,
        "not_Rust_MCP_or_SSH_qualification": True,
        "historical_continuous_custody_proved": False,
        "packet_independent_bytes_proof": False}
    try:
        # This entry may be used without the carrier. Bind the complete live
        # tree and the original interpreter before the first product import
        # or launch of the original process-owner implementation.
        fresh_source = source_snapshot(binding["spec"], directory, transport_deadline)
        source_projection = {key: value for key, value in fresh_source.items() if key != "map_raw"}
        require(source_projection == binding["snapshot"]["source"],
                "source changed before owner/product import")
        fresh_tools = tool_snapshot(binding["spec"], transport_deadline)
        require(fresh_tools == binding["snapshot"]["tools"], "tools changed before owner launch")
        result["pre_dispatch_source"] = save_json(output / "pre-dispatch-source.json", source_projection)
        result["pre_dispatch_tools"] = save_json(output / "pre-dispatch-tools.json", fresh_tools)
        activate_source({"root": str(source_root)})
        from tools.hia_selfhost_process_owner import run_owned
        command = [binding["spec"]["python"]["argv_path"], "-B",
            str(directory / "run_platform_producer.py"), "--child",
            "--binding", str(args.binding), "--binding-sha256", args.binding_sha256,
            "--preparation-sha256", args.preparation_sha256,
            "--methods-sha256", args.methods_sha256, "--target", args.target,
            "--output", str(output)]
        save_json(output / "parent-intent.json", {"command": command,
            "binding": binding_info, "qualification_seconds": 180, "cleanup_seconds": 3,
            "env": clean_env(tmp), "cwd": str(source_root), "prior": prior})
        owned = run_owned(command, cwd=source_root, env=clean_env(tmp),
            stdout_path=output / "worker.stdout", stderr_path=output / "worker.stderr",
            receipt_path=output / "process-owner.json",
            qualification_seconds=180, cleanup_seconds=3)
        owned_ref = save_json(output / "owned-result.json", owned)
        result.update(owned_result=owned_ref, owned_result_sha256=owned_ref["sha256"])
        # Preserve the original owner return even on HOLD/FAIL. It includes the
        # actually observed supervisor exit; the raw owner file alone does not.
        owner_ok(owned)
        owner_raw, owner_file = read_file(output / "process-owner.json", 4 << 20)
        require(owned.get("receipt_sha256") == owner_file["sha256"], "original raw owner receipt SHA")
        owner_request_raw, owner_request_info = read_file(
            output / "process-owner.json.request.json", 1 << 20)
        request = document(owner_request_raw)
        require(request["command"] == command and request["implementation_sha256"] == OWNER_SHA
                and request["qualification_seconds"] == 180 and request["cleanup_seconds"] == 3,
                "original owner request identity/budget")
        owner_stdout, owner_stdout_info = read_file(output / "process-owner.json.stdout.log", 2 << 20)
        owner_stderr, owner_stderr_info = read_file(output / "process-owner.json.stderr.log", 2 << 20)
        child_raw, child_info = read_file(output / "worker-report.json", 8 << 20)
        report = document(child_raw)
        stdout, stdout_ref = read_file(output / "worker.stdout", 2 << 20)
        stderr, stderr_ref = read_file(output / "worker.stderr", 2 << 20)
        printed = document(stdout)
        require(not stderr and printed == {"status": "PASS", "target": args.target,
            "report": {key: child_info[key] for key in ("path", "bytes", "sha256")}},
            "original child exit/stdout/report binding")
        require(report["status"] == "PASS" and report["inside_original_deadline"] is True
                and report["binding_sha256"] == args.binding_sha256 and report["objects"] == 11
                and report["source_and_inputs_stable"] is True and report["target"] == args.target,
                "original eleven-object workload outcome")
        before_raw, _ = exact_ref(report["before"], limit=8 << 20)
        after_raw, _ = exact_ref(report["after"], limit=8 << 20)
        require(before_raw == after_raw and document(before_raw) == binding["snapshot"],
                "complete original source/tools/inputs/method before/after")
        streams = verify_streams(output, report)
        expected_order = [row["name"] for row in report["subjects"]]
        require(len(expected_order) == len(set(expected_order)) == 11,
                "eleven unique original subject records")
        records = save_json(output / "subject-records.json", report["subjects"])
        require(records["sha256"] == report["subject_records_sha256"], "original row digest")
        method_inputs(directory, args.methods_sha256)
        check_deadline(transport_deadline)
        result.update(status="PASS", objects=11, subject_records=records,
            subject_records_sha256=records["sha256"],
            source_manifest_sha256=report["source_manifest_sha256"],
            source_files=FILES, source_bytes=SOURCE_BYTES,
            installation=report["installation"], profile_sha256=report["profile_sha256"],
            owner_binding=report["owner_binding"], worker_report=child_info,
            original_owner_file=owner_file, original_owner_request=owner_request_info,
            original_supervisor_stdout=owner_stdout_info, original_supervisor_stderr=owner_stderr_info,
            original_child_stdout=stdout_ref, original_child_stderr=stderr_ref,
            worker_streams=streams, qualification_before_after_identical=True)
    except BaseException as exc:
        result["error"] = {"type": type(exc).__name__, "message": str(exc),
                           "traceback": traceback.format_exc()}
    result["parent_finished_monotonic_ns"] = time.monotonic_ns()
    result["parent_publication_within_transport"] = (
        result["parent_finished_monotonic_ns"] < transport_deadline)
    if not result["parent_publication_within_transport"]:
        result["status"] = "FAIL"
    summary = save_json(output / "qualification-summary.json", result)
    print(json.dumps({"status": result["status"], "target": args.target,
                      "summary": summary, "owned_result": result.get("owned_result")},
                     sort_keys=True), flush=True)
    return 0 if result["status"] == "PASS" else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--child", action="store_true")
    parser.add_argument("--binding", required=True, type=Path)
    parser.add_argument("--binding-sha256", required=True)
    parser.add_argument("--preparation-sha256", required=True)
    parser.add_argument("--methods-sha256", required=True)
    parser.add_argument("--target", required=True, choices=TARGETS)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--prior-sha256")
    args = parser.parse_args()
    args.binding = ordinary_absolute(str(args.binding))
    args.output = ordinary_absolute(str(args.output))
    if args.prior is not None:
        args.prior = ordinary_absolute(str(args.prior))
    return child(args) if args.child else parent(args)


if __name__ == "__main__":
    raise SystemExit(main())
