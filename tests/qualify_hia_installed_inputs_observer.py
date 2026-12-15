"""Four failure-observation controls; these are not the full native rebuild."""
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).absolute().parents[1]
spec = importlib.util.spec_from_file_location(
    "installed_inputs_observer", ROOT / ".github/scripts/qualify_hia_installed_native_inputs.py")
observer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(observer)
m = observer.m


def main():
    output = Path(sys.argv[1]).absolute()
    os.umask(0o077)
    m.require(not output.exists(), "fresh observer-control output required")
    output.mkdir(mode=0o700)
    (output / "logs").mkdir(mode=0o700)
    report = {"schema": "hepta.audit.installed-input-observer-controls.v1", "passed": False,
              "full_native_rebuild_qualified": False, "native_product_executed": False,
              "commands": [], "controls": []}
    try:
        owner, guard, relation = observer.prepare_outer_owner(output)
        report["outer_owner_source"] = relation

        def invoke(label, source, budget):
            try:
                observer.run_observed([sys.executable, "-I", "-S", "-B", "-c", source],
                    label=label, timeout=budget, owner=owner, source_guard=guard,
                    log_dir=output / "logs", report=report, cwd=ROOT)
            except BaseException:
                return report["commands"][-1]
            raise AssertionError("negative observer control unexpectedly succeeded: " + label)

        row = invoke("nonzero", "import os; os.write(1,b'visible stdout\\n'); "
                     "os.write(2,b'visible stderr\\n'); raise SystemExit(7)", 5)
        m.require(row["returncode"] == 7 and row["terminal_status"] == "QUALIFICATION_FAILED"
                  and row["timed_out"] is False and row["evidence_complete"] is True
                  and row["owner"]["cleanup"]["observed_echild"] is True
                  and row["owner"]["cleanup"]["complete"] is True,
                  "failed stage terminal observation differs")
        for stream in ("stdout", "stderr"):
            actual = (output / "logs" / ("nonzero." + stream)).read_bytes()
            m.require(row[stream] == m.pin(actual) and actual, "failed stage complete stream differs")
        report["controls"].append({"id": "failed_stage_retains_terminal_and_full_streams", "passed": True})

        row = invoke("timeout", "import os,time\npid=os.fork()\n"
                     "if pid==0:\n os.setsid(); os.write(1,b'descendant\\n'); time.sleep(30)\n"
                     "else:\n os.write(1,b'leader\\n'); time.sleep(30)\n", 1)
        owned = row["owner"]
        m.require(row["timed_out"] is True and row["terminal_status"] == "QUALIFICATION_TIMEOUT"
                  and row["returncode"] == -9 and row["evidence_complete"] is True
                  and owned["cleanup"]["complete"] is True and owned["cleanup"]["observed_echild"] is True
                  and owned["cleanup"]["remaining_direct_children"] == []
                  and len(owned["direct_and_adopted_children"]) == 2
                  and any(item["pid"] == item["sid"] and item["pid"] != owned["qualification_pid"]
                          for item in owned["direct_and_adopted_children"]),
                  "timeout did not retain detached descendant cleanup")
        raw = (output / "logs/timeout.stdout").read_bytes()
        m.require(b"leader\n" in raw and b"descendant\n" in raw and row["stdout"] == m.pin(raw),
                  "timeout complete stream not retained")
        report["controls"].append({"id": "timeout_retains_deadline_and_detached_child_echild", "passed": True})

        payload = output / "fixture-payload"
        payload.mkdir(mode=0o700)
        expected, physical = {}, {}
        for name, raw in (("first.bin", b"source-A"), ("second.bin", b"source-B")):
            m.create(payload / name, raw)
            expected[name] = {**m.pin(raw), "mode": 0o400}
            physical[name] = m.identity((payload / name).stat(follow_symlinks=False))
        first = payload / "first.bin"
        os.chmod(first, 0o600)
        with first.open("wb") as stream:
            stream.write(b"source-X")
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(first, 0o400)
        inventory = {"files": expected}
        after = observer.observe_payload_after(payload, inventory, physical)
        m.require(after["passed"] is False and after["observed_files"] == 2
                  and after["files"]["first.bin"]["content_complete"] is True
                  and after["files"]["first.bin"]["passed"] is False
                  and after["files"]["second.bin"]["passed"] is True
                  and after["exact_file_set"] is True,
                  "payload observation stopped after its first mismatch")
        m.create(output / "PAYLOAD_CONTROL.json", m.json_bytes(after))
        report["controls"].append({"id": "payload_checks_later_input_after_first_difference", "passed": True})

        class OriginalStageError(RuntimeError):
            pass
        original = OriginalStageError("original-stage-error")
        final_root = output / "finally-control"
        final_root.mkdir(mode=0o700)
        (final_root / "transport").mkdir(mode=0o700)
        failed_report = {"schema": "hepta.audit.observer-original-error-control.v1",
                         "passed": False, "commands": []}
        try:
            try:
                raise original
            except BaseException:
                failed_report["error"] = traceback.format_exc()
                raise
            finally:
                observer.finish_report(failed_report, final_root, payload, inventory, physical, sys.exc_info()[1])
        except OriginalStageError as error:
            m.require(error is original, "final observation replaced the original exception object")
        else:
            raise AssertionError("original stage exception was swallowed")
        saved = m.read_json((final_root / "RESULT.json").read_bytes())
        observed = m.read_json((final_root / "transport/PAYLOAD_AFTER.json").read_bytes())
        m.require(saved["passed"] is False and "original-stage-error" in saved["error"]
                  and saved["final_observation_errors"] and observed["observed_files"] == 2
                  and observed["files"]["second.bin"]["passed"] is True,
                  "final failure evidence is incomplete")
        report["controls"].append({"id": "finally_failure_preserves_original_exception", "passed": True})
        guard()
        report["passed"] = len(report["controls"]) == 4
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        m.create(output / "RESULT.json", m.json_bytes(report))
        print(json.dumps({"passed": report["passed"], "controls": report["controls"]}, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
