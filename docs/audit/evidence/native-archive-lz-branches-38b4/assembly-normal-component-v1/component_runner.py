"""Original component collector, with the actual 20s VM-plan call limit and argv/environment."""
import os
import signal
import subprocess
import time
from observation_io import capture, error_record, pin, save_json, save_raw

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


def native_call(label, image, arguments, payload, output, result, expected_returncode=0):
    if type(expected_returncode) is not int or expected_returncode not in (0, 2):
        raise ValueError("only original compiler acceptance/refusal statuses are admitted")
    folder = output / "calls" / label
    folder.mkdir(mode=0o700)
    save_raw(folder / "stdin.bin", payload)
    image_raw, image_before = capture(image)
    if not image_raw.startswith(b"\x7fELF"):
        raise ValueError("selected normal compiler image is not ELF")
    row = {
        "label": label, "image_path": str(image), "image_before": image_before,
        "argv": list(arguments), "stdin": pin(payload),
        "timeout_seconds": 20, "term_seconds": 3, "kill_seconds": 3,
        "expected_returncode": expected_returncode,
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
                row["argv"], executable=str(image), stdin=inp, stdout=out, stderr=err,
                cwd=output / "work", start_new_session=True, close_fds=True,
                env={"PATH": "", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC"})
            row["pid"] = proc.pid
            try:
                proc.wait(timeout=20)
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
            if row["timed_out"] or proc.returncode != expected_returncode:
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


