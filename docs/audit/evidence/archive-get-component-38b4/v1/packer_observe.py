"""Build the existing normal HIA archive packer, retaining every native stream.

Packed archive outputs remain inert. The original must equal the recovered
normal product in full before accepting the candidate.
"""
from pathlib import Path
import json
import os
import platform
import signal
import subprocess
import time

from observation_io import capture, error_record, pin, require_pin
from observation_io import save_json, save_raw, snapshot_paths

HERE = Path(__file__).resolve().parent
INPUT_PIN = {
    "bytes": 3246,
    "sha256": "4216a560ea9354a60407cc4f8380b5c6709461ece6b3fe373129b41c98f683ed",
    "git_blob": "6436f75cf852d1ac3284164db691d45ac3de79a8",
}


def group_present(pid):
    try:
        os.killpg(pid, 0)
    except ProcessLookupError:
        return False
    return True


def send_group(pid, sig):
    try:
        os.killpg(pid, sig)
    except ProcessLookupError:
        pass


def native_call(label, image, arguments, payload, output, result):
    folder = output / "calls" / label
    folder.mkdir(mode=0o700)
    save_raw(folder / "stdin.bin", payload)
    image_raw, image_before = capture(image)
    if not image_raw.startswith(b"\x7fELF"):
        raise ValueError("selected normal compiler image is not ELF")
    row = {
        "label": label, "image_path": str(image), "image_before": image_before,
        "argv": [str(image), *arguments], "stdin": pin(payload),
        "timeout_seconds": 60, "term_seconds": 3, "kill_seconds": 3,
        "timed_out": False, "returncode": None, "root_reaped": False,
        "historical_descendant_inventory_complete": False,
    }
    result["calls"].append(row)
    proc = None
    error = None
    started = time.monotonic_ns()
    try:
        with (folder / "stdin.bin").open("rb") as inp, \
                (folder / "stdout.bin").open("xb") as out, \
                (folder / "stderr.bin").open("xb") as err:
            proc = subprocess.Popen(
                row["argv"], stdin=inp, stdout=out, stderr=err,
                cwd=output / "work", start_new_session=True, close_fds=True,
                env={"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C",
                     "TMPDIR": str(output / "work")})
            row["pid"] = proc.pid
            try:
                proc.wait(timeout=60)
            except subprocess.TimeoutExpired:
                row["timed_out"] = True
                send_group(proc.pid, signal.SIGTERM)
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    send_group(proc.pid, signal.SIGKILL)
                    proc.wait(timeout=3)
            row["returncode"] = proc.returncode
            row["root_reaped"] = proc.returncode is not None
            row["group_present_after_wait"] = group_present(proc.pid)
            if row["group_present_after_wait"]:
                send_group(proc.pid, signal.SIGKILL)
                raise RuntimeError("unexpected remaining compiler process group")
            if row["timed_out"] or proc.returncode != 0:
                raise RuntimeError("normal native component failed: " + label)
    except BaseException as exc:
        error = exc
        row["error"] = error_record(exc)
    finally:
        finish_call(row, proc, folder, image, image_before, started)
    if error is not None:
        raise error
    if row.get("observation_error") or not row.get("image_unchanged"):
        raise RuntimeError("component observation failed: " + label)
    stdout, _ = capture(folder / "stdout.bin")
    stderr, _ = capture(folder / "stderr.bin")
    if stderr:
        raise ValueError("unexpected native component diagnostics: " + label)
    return stdout


def finish_call(row, proc, folder, image, image_before, started):
    errors = {}
    if proc is not None:
        try:
            if proc.poll() is None:
                send_group(proc.pid, signal.SIGKILL)
                proc.wait(timeout=3)
            row["returncode"] = proc.returncode
            row["root_reaped"] = proc.returncode is not None
            row["group_present_after_cleanup"] = group_present(proc.pid)
            if row["group_present_after_cleanup"]:
                raise RuntimeError("compiler group remained after cleanup")
        except BaseException as exc:
            errors["cleanup"] = error_record(exc)
    row["wall_ns"] = time.monotonic_ns() - started
    for stream in ("stdin", "stdout", "stderr"):
        try:
            raw, observed = capture(folder / (stream + ".bin"))
            row[stream] = pin(raw)
            row[stream + "_observed"] = observed
        except BaseException as exc:
            errors[stream] = error_record(exc)
    try:
        _, after = capture(image)
        row["image_after"] = after
        row["image_unchanged"] = after == image_before
        if not row["image_unchanged"]:
            raise ValueError("compiler image changed during call")
    except BaseException as exc:
        errors["image"] = error_record(exc)
    row["observation_error"] = errors
    save_json(folder / "RESULT.json", row)


def main():
    started = time.monotonic_ns()
    os.umask(0o077)
    output = HERE / "attempt001"
    output.mkdir(mode=0o700)
    (output / "calls").mkdir(mode=0o700)
    (output / "work").mkdir(mode=0o700)
    result = {
        "schema": "hepta.archive-get-normal-packer-build.v1", "status": "STARTED",
        "calls": [], "inputs_before": None, "inputs_after": None,
        "archive_payload_executed": False, "whole_cold_qualified": False,
        "performance_claimed": False, "executed_python_code_attested": False,
        "host": {"machine": platform.machine(), "release": platform.release(),
                 "system": platform.system()},
    }
    frozen_paths = [HERE / "INPUTS.json", HERE / "observe.py", HERE / "observation_io.py"]
    error = None
    try:
        if platform.system() != "Linux" or platform.machine() != "x86_64":
            raise ValueError("normal compiler images require Linux x86-64")
        config_raw, _ = capture(HERE / "INPUTS.json")
        require_pin(config_raw, INPUT_PIN)
        config = json.loads(config_raw)
        if (config["native_calls"], config["timeout_seconds"], config["term_seconds"],
                config["kill_seconds"]) != (6, 60, 3, 3):
            raise ValueError("original component call budget differs")
        paths = {key: Path(row["path"]) for key, row in config["inputs"].items()}
        frozen_paths.extend(paths.values())
        raw_inputs = {}
        for key, path in paths.items():
            raw, _ = capture(path)
            require_pin(raw, config["inputs"][key])
            raw_inputs[key] = raw
        before = snapshot_paths(frozen_paths)
        result["inputs_before"] = before
        save_json(output / "INPUTS_BEFORE.json", before)
        if before["errors"]:
            raise ValueError("complete input observation failed")
        core = native_call("01-packer-core", paths["assembly"], ["--agent-compact"],
                           raw_inputs["packer_hia"], output, result)
        core_value = json.loads(core)
        result["native_core"] = pin(core)
        result["native_core_top_keys"] = sorted(core_value)
        wire = native_call("02-packer-project", paths["projector"], [],
                           b"[" + core + b',"f0",1]', output, result)
        if wire[:8] != b"HIAERW02":
            raise ValueError("normal projector wire magic differs")
        flat = native_call("03-packer-flat", paths["backend"], [], wire, output, result)
        if not flat or len(flat) >= (1 << 20):
            raise ValueError("normal packer flat output is empty or oversized")
        executable = native_call("04-packer-transport", paths["filter"], [],
                                 b"HIAFLT01" + len(flat).to_bytes(8, "little") + flat,
                                 output, result)
        if executable[:4] != b"\x7fELF":
            raise ValueError("normal packer transport did not produce ELF")
        packer = output / "normal-packer.elf"
        save_raw(packer, executable)
        packer.chmod(0o700)
        frozen_paths.append(packer)
        result["derived_packer_before"] = capture(packer)[1]
        for key in ("original", "candidate"):
            policy = raw_inputs[key + "_policy"]
            sha = raw_inputs["sha256"]
            request = b"HIAQAP01" + len(policy).to_bytes(8, "little") + len(sha).to_bytes(8, "little") + policy + sha
            archive = native_call("05-original-archive" if key == "original" else "06-candidate-archive",
                                  packer, [], request, output, result)
            if key == "original" and archive != raw_inputs["original_elf"]:
                raise ValueError("normal baseline archive reproduction is not byte exact")
            if archive[:4] != b"\x7fELF" or len(archive) != 827 + len(policy) + len(sha):
                raise ValueError("normal archive image layout differs")
            save_raw(output / (key + "-archive.elf"), archive)
            result[key + "_archive"] = pin(archive)
        result["original_archive_full_byte_equal"] = True
        result["status"] = "NORMAL_PACKER_BUILD_PASS"
    except BaseException as exc:
        error = exc
        result["status"] = "FAIL"
        result["error"] = error_record(exc)
    finally:
        after = snapshot_paths(frozen_paths)
        result["inputs_after"] = after
        save_json(output / "INPUTS_AFTER.json", after)
        original_after = {"files": {k: v for k, v in after["files"].items()
                                  if k in (result["inputs_before"] or {}).get("files", {})},
                          "errors": after["errors"]}
        unchanged = result["inputs_before"] is not None and original_after == result["inputs_before"]
        if "derived_packer_before" in result:
            unchanged = unchanged and after["files"].get(str(output / "normal-packer.elf")) == result["derived_packer_before"]
        result["complete_input_bytes_and_physical_identity_unchanged"] = unchanged
        if not unchanged:
            result["status"] = "FAIL"
        result["wall_ns"] = time.monotonic_ns() - started
        save_json(output / "RESULT.json", result)
    print(json.dumps({"status": result["status"], "calls": len(result["calls"]),
                      "wall_ns": result["wall_ns"], "error": result.get("error")}))
    if error is not None:
        raise error
    if result["status"] != "NORMAL_PACKER_BUILD_PASS":
        raise RuntimeError("normal packer observation failed")


if __name__ == "__main__":
    main()

