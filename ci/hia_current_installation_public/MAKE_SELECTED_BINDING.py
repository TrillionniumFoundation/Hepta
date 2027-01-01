#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Materialize the actual carrier identity without a self-referential Git pin.

The template binds final Core/Runtime and complete source bytes. Only the
already checked-out V4 carrier raw commit is filled here. This writes no ref,
changes no source, launches no installation and invents no GitHub context.
"""
from __future__ import annotations
import argparse
import ast
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time
import traceback

_DEADLINE = None
SCHEMA = "hepta.audit.selected-release-input-bridge.v1"
NAMES = {"DRIVER.py", "SSH_WRAPPER.py", "CARGO_EXECUTABLE.py",
         "selected_connected_metadata.py", "selected_connected_business.py",
         "selected_installation_bridge.py", "MAKE_SELECTED_BINDING.py", "V4_FOUNDATION.py"}
FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
          "st_size", "st_mtime_ns", "st_ctime_ns")


def need(value, message):
    if not value:
        raise ValueError(message)


def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                       allow_nan=False) + "\n").encode()


def pairs(items):
    result = {}
    for key, value in items:
        need(key not in result, "duplicate input JSON key")
        result[key] = value
    return result


def doc(raw):
    return json.loads(raw.decode(), object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def read(path, maximum=4 << 20):
    path = Path(path)
    need(path.is_absolute() and path.resolve(strict=True) == path, "ordinary source path required")
    before = path.lstat()
    need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
         and before.st_uid in (0, os.geteuid()) and before.st_mode & 0o7022 == 0
         and 0 < before.st_size <= maximum, "source physical bound differs")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        need(tuple(getattr(os.fstat(fd), key) for key in FIELDS) == tuple(getattr(before, key) for key in FIELDS),
             "source open changed")
        raw = bytearray()
        while len(raw) < before.st_size:
            if _DEADLINE is not None:
                need(time.monotonic_ns() < _DEADLINE, "binding metadata read deadline expired")
            part = os.read(fd, min(65536, before.st_size - len(raw)))
            need(bool(part), "source truncated")
            raw.extend(part)
        need(not os.read(fd, 1) and tuple(getattr(os.fstat(fd), key) for key in FIELDS)
             == tuple(getattr(before, key) for key in FIELDS)
             == tuple(getattr(path.lstat(), key) for key in FIELDS), "source changed")
        return bytes(raw), {key: getattr(before, key) for key in FIELDS}
    finally:
        os.close(fd)


def identity(value):
    need(type(value) is dict and set(value) == {"head", "tree", "parents"}
         and all(type(value[key]) is str and re.fullmatch("[0-9a-f]{40}", value[key])
                 for key in ("head", "tree"))
         and type(value["parents"]) is list and 1 <= len(value["parents"]) <= 3
         and len(set(value["parents"])) == len(value["parents"])
         and all(type(parent) is str and re.fullmatch("[0-9a-f]{40}", parent) for parent in value["parents"]),
         "explicit ordinary head/tree/ordered parents required")
    return value


def plan_identity(value):
    if "parents" in value:
        need("parent" not in value, "ambiguous plan parent representation")
        parents = value["parents"]
    else:
        need(type(value.get("parent")) is str, "explicit plan parent required")
        parents = [value["parent"]]
    return identity({"head": value["head"], "tree": value["tree"], "parents": parents})


def template(bundle, path, fixed=None, before=None):
    fixed = {} if fixed is None else fixed
    before = {} if before is None else before
    raw, physical = read(path)
    fixed["template"] = (path, raw, physical, 4 << 20)
    value = doc(raw)
    need(type(value) is dict and set(value) == {
        "schema", "ready", "carrier_selection", "core", "runtime", "sources", "foundation_profile"}
         and value["schema"] == SCHEMA + ".template" and value["ready"] is True
         and value["carrier_selection"] == "actual-original-v4-carrier-raw-commit",
         "final source template is unbound or selects an unsupported carrier")
    need(value["foundation_profile"] in ("github-disposable-ssh-v1", "private-local-ssh-v1"),
         "explicit original V4 environment profile required")
    identity(value["core"])
    identity(value["runtime"])
    need(type(value["sources"]) is dict and set(value["sources"]) == NAMES,
         "all eight reviewed external source files required")
    for name, expected in value["sources"].items():
        need(type(expected) is dict and set(expected) == {"bytes", "sha256"},
             "closed complete source pin required")
        source, native = read(bundle / name)
        before[name] = (source, native)
        need(pin(source) == expected, "complete bridge source differs: " + name)
        ast.parse(source, filename=str(bundle / name))
    core_raw, core_native = read(bundle / "PLAN.json")
    fixed["core_plan"] = (bundle / "PLAN.json", core_raw, core_native, 4 << 20)
    runtime_raw, runtime_native = read(bundle / "SSH_PLAN.json")
    fixed["runtime_plan"] = (bundle / "SSH_PLAN.json", runtime_raw, runtime_native, 4 << 20)
    core_plan, runtime_plan = doc(core_raw), doc(runtime_raw)
    need(runtime_plan["environment_profile"] == value["foundation_profile"],
         "bridge and original SSH environment profiles differ")
    need(core_plan["ready"] is True and runtime_plan["ready"] is True
         and plan_identity(core_plan["expected_core"]) == value["core"]
         and plan_identity(runtime_plan["expected_runtime"]) == value["runtime"]
         and runtime_plan["core_plan_sha256"] == pin(core_raw)["sha256"],
         "selected bridge differs from the actual activated original V4 plans")
    return value, fixed, before


def save(path, raw):
    need(path.is_absolute() and path.resolve(strict=False) == path
         and path.parent.is_dir() and not path.exists(), "fresh ordinary binding output required")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    try:
        pending = memoryview(raw)
        while pending:
            count = os.write(fd, pending)
            need(count > 0, "incomplete output")
            pending = pending[count:]
        os.fsync(fd)
    finally:
        os.close(fd)
    return {"path": str(path), **pin(raw)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--template", type=Path, required=True)
    parser.add_argument("--check-template", action="store_true")
    parser.add_argument("--chain", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--expected-carrier-head")
    args = parser.parse_args()
    need(sys.flags.isolated and sys.dont_write_bytecode, "Python -I -B required")
    start = time.monotonic_ns()
    deadline = start + 180_000_000_000
    global _DEADLINE
    _DEADLINE = deadline
    bundle = args.bundle.absolute()
    fixed, before = {}, {}
    record = {"schema": SCHEMA + ".binding-materialization", "status": "STARTED",
              "started_ns": start, "deadline_ns": deadline, "projects_executed": 0,
              "github_fields_manufactured": False, "source_mutations": 0, "commands": [],
              "actual_python": sys.version, "error": None, "closure": []}
    try:
        need(bundle.resolve(strict=True) == bundle, "normal bundle required")
        value, _, _ = template(bundle, args.template.absolute(), fixed, before)
        record["source_pins"] = value["sources"]
        if not args.check_template:
            need(args.chain is not None and args.output is not None
                 and re.fullmatch("[0-9a-f]{40}", args.expected_carrier_head or ""),
                 "actual completed V4 chain/output/carrier identity required")
            data_path = args.chain.absolute() / "scenario/RUNTIME_INPUT.json"
            data_raw, data_native = read(data_path)
            fixed["actual_original_runtime_input"] = (data_path, data_raw, data_native, 4 << 20)
            data = doc(data_raw)
            carrier = Path(data["transport_root"])
            need(bundle.is_relative_to(carrier) and data["transport_head"] == args.expected_carrier_head
                 and data["plan_value"]["environment_profile"] == value["foundation_profile"],
                 "source carrier/profile differs from the original V4 input")
            git_path = Path(data["tools"]["git"]["path"])
            git_raw, git_native = read(git_path, 32 << 20)
            fixed["actual_original_git"] = (git_path, git_raw, git_native, 32 << 20)
            need(pin(git_raw) == {key: data["tools"]["git"][key] for key in ("bytes", "sha256")},
                 "complete original V4 Git tool differs")
            environment = {"HOME": os.environ["HOME"], "PATH": "/usr/bin:/bin",
                "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC",
                "GIT_OPTIONAL_LOCKS": "0", "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_NO_LAZY_FETCH": "1", "GIT_TERMINAL_PROMPT": "0"}
            results = {}
            for label, tail in (("raw", ["cat-file", "commit", "HEAD"]), ("head", ["rev-parse", "HEAD"]),
                                ("clean", ["status", "--porcelain", "--untracked-files=no"])):
                need(time.monotonic_ns() < deadline, "binding metadata deadline expired")
                argv = [str(git_path), "--no-replace-objects", "--no-optional-locks",
                        "-C", str(carrier), *tail]
                command = {"label": label, "argv": argv, "environment": environment,
                           "started_ns": time.monotonic_ns(), "returncode": None,
                           "timed_out": False, "error": None, "seconds": 30}
                record["commands"].append(command)
                out = err = b""
                try:
                    result = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, env=environment,
                        timeout=min(30, max(0.001, (deadline - time.monotonic_ns()) / 1e9)), check=False)
                    out, err = result.stdout, result.stderr
                    command["returncode"] = result.returncode
                except subprocess.TimeoutExpired as error:
                    out, err = error.stdout or b"", error.stderr or b""
                    command["timed_out"] = True
                    command["error"] = repr(error)
                    raise
                except BaseException as error:
                    command["error"] = repr(error)
                    raise
                finally:
                    command["finished_ns"] = time.monotonic_ns()
                    command["stdout"] = {**pin(out), "base64": base64.b64encode(out).decode("ascii")}
                    command["stderr"] = {**pin(err), "base64": base64.b64encode(err).decode("ascii")}
                need(command["returncode"] == 0 and not err and command["finished_ns"] < deadline,
                     "original read-only Git metadata failed")
                results[label] = out
            header = results["raw"].split(b"\n\n", 1)[0].splitlines()
            actual = identity({"head": results["head"].decode().strip(),
                "tree": next(line[5:].decode() for line in header if line.startswith(b"tree ")),
                "parents": [line[7:].decode() for line in header if line.startswith(b"parent ")]})
            need(actual["head"] == args.expected_carrier_head and not results["clean"]
                 and hashlib.sha1(b"commit " + str(len(results["raw"])).encode() + b"\0"
                                  + results["raw"]).hexdigest() == actual["head"],
                 "actual complete carrier raw object or clean source differs")
            binding = {"schema": SCHEMA + ".binding", "ready": True, "carrier": actual,
                       **{key: value[key] for key in ("core", "runtime", "sources", "foundation_profile")}}
            record["binding"] = save(args.output.absolute(), wire(binding))
        record["status"] = "PASS_SOURCE_BINDING_METADATA_ONLY"
    except BaseException as error:
        record.update(status="FAIL", error={"type": type(error).__name__, "message": str(error),
                                           "traceback": traceback.format_exc()})
    finally:
        for name, (path, raw, physical, maximum) in fixed.items():
            try:
                actual = read(path, maximum)
                record.setdefault("inputs_after", {})[name] = {"status": "OBSERVED", "native9": actual[1]}
                need(actual == (raw, physical), "complete binding input bytes/native9 changed")
                record["inputs_after"][name]["status"] = "PASS"
            except BaseException as error:
                record.setdefault("inputs_after", {}).setdefault(name, {})["status"] = "FAIL"
                record["closure"].append({"domain": name, "error": repr(error)})
        for name, prior in before.items():
            try:
                actual = read(bundle / name)
                record.setdefault("sources_after", {})[name] = {"status": "OBSERVED", "native9": actual[1]}
                need(actual == prior, "complete external source bytes/native9 changed")
                record["sources_after"][name]["status"] = "PASS"
            except BaseException as error:
                record.setdefault("sources_after", {}).setdefault(name, {})["status"] = "FAIL"
                record["closure"].append({"domain": "source:" + name, "error": repr(error)})
        record["finished_ns"] = time.monotonic_ns()
        if record["finished_ns"] >= deadline:
            record["closure"].append({"domain": "absolute_deadline", "error": "expired"})
        if record["closure"]:
            record["status"] = "FAIL"
        if args.output is not None:
            save(args.output.absolute().with_name(args.output.name + ".OBSERVATION.json"), wire(record))
    print(json.dumps(record, sort_keys=True))
    return 0 if record["status"] == "PASS_SOURCE_BINDING_METADATA_ONLY" and time.monotonic_ns() < deadline else 1


if __name__ == "__main__":
    raise SystemExit(main())
