"""Check the private-header arithmetic and initialization model with pinned Lean."""
from pathlib import Path
import argparse, hashlib, json, os, stat, subprocess, sys, time, traceback
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.hia_selfhost_process_owner import run_owned

THEOREMS = ["pack32_bounded","masked_low32","masked_little_endian_word","packed_word64_bounded","field_eight_within_prefix","initialized_header_word_readable","filled_header_word_initialized","write_preserves_initialization","writes_preserve_initialization","filled_then_written_header_readable","header_word_inside_workspace","initialized_reads_match","initialized_read64_mask_eq_read32","filled_then_written_read64_mask_eq_read32"]
SOURCE_PATHS = (
    "formal/HiaInitializationPrefix.lean",
    "formal/HiaPrivateHeaderWord32.lean",
    "formal/toolchain-lock.json",
    "formal/proof-dependencies.txt",
    "tools/install_hia_proof_checker.py",
    "tools/hia_selfhost_process_owner.py",
    "tools/check_hia_private_header_word32.py",
)

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}

def capture(path):
    path = Path(path)
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_size > 512*1024*1024:
        raise ValueError("expected bounded regular proof input: " + str(path))
    stamp = lambda s: [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
                       s.st_size, s.st_mtime_ns, s.st_ctime_ns]
    sha = hashlib.sha256()
    git = hashlib.sha1(b"blob "+str(before.st_size).encode()+b"\0")
    extent = 0
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        while block := stream.read(1048576):
            extent += len(block); sha.update(block); git.update(block)
        after = os.fstat(stream.fileno())
    if extent != before.st_size or not stamp(before) == stamp(opened) == stamp(after) == stamp(path.lstat()):
        raise ValueError("proof input changed during complete capture")
    return {"bytes": extent, "sha256": sha.hexdigest(), "git_blob": git.hexdigest(),
            "physical": stamp(before)}

def save(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True)+"\n")

def sources():
    return {name: capture(ROOT / name) for name in SOURCE_PATHS}

def checker_files(root):
    rows = {}
    for path in sorted(root.rglob("*")):
        if path.is_dir():
            continue
        actual = path.resolve(strict=True)
        if not actual.is_relative_to(root):
            raise ValueError("checker dependency escapes its authenticated installation")
        rows[path.relative_to(root).as_posix()] = capture(actual)
    return rows

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    lean = args.lean.resolve(strict=True)
    out = args.output.absolute()
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    work = out / "work"; work.mkdir(mode=0o700)
    start = time.monotonic_ns()
    report = {"schema": "hepta.private-header-word32.lean-model.v1", "status": "STARTED",
              "calls": [], "new_theorems": THEOREMS, "theorem_count": len(THEOREMS),
              "hia_native_product_executed": False, "whole_compiler_proved": False,
              "executed_python_code_attested": False,
              "source_scope": "seven committed checker/model inputs; whole checkout qualification is separate",
              "source_dominance_bridge_machine_checked": False, "whole_cold_qualified": False}
    before = None; checker_before = None; failure = None
    checker_root = lean.parent.parent
    try:
        before = sources(); save(out/"SOURCE_BEFORE.json", before)
        lock = json.loads((ROOT/"formal/toolchain-lock.json").read_bytes())
        checker_before = checker_files(checker_root); save(out/"CHECKER_BEFORE.json", checker_before)
        if capture(lean)["sha256"] != lock["lean_binary_sha256"] or lock["version"] != "4.19.0":
            raise ValueError("Lean binary differs from existing exact lock")
        head = subprocess.run(["git","rev-parse","HEAD"], cwd=ROOT, check=True,
                              capture_output=True, text=True, timeout=10).stdout.strip()
        if head != os.environ["HIA_PROOF_SOURCE_COMMIT"]:
            raise ValueError("checkout HEAD differs from the selected source")
        report["source_head"] = head
        report["checker_binary"] = capture(lean)
        for name in SOURCE_PATHS:
            committed = subprocess.run(["git","show","HEAD:"+name], cwd=ROOT, check=True,
                                       capture_output=True, timeout=10).stdout
            if pin(committed) != {k:before[name][k] for k in ("bytes","sha256","git_blob")}:
                raise ValueError("proof source differs from its committed full bytes")

        for module in ("HiaInitializationPrefix", "HiaPrivateHeaderWord32"):
            copied = work/(module+".lean")
            copied.write_bytes((ROOT/"formal"/(module+".lean")).read_bytes())
            if pin(copied.read_bytes()) != {k:before["formal/"+module+".lean"][k] for k in ("bytes","sha256","git_blob")}:
                raise ValueError("complete copied theorem source differs")
            target = out/module; target.mkdir(mode=0o700)
            command = [str(lean), "-o", str(work/(module+".olean")), str(copied)]
            owner = run_owned(command, cwd=work,
                env={"PATH":"/usr/bin:/bin", "LANG":"C", "LC_ALL":"C", "LEAN_PATH":str(work)},
                stdout_path=target/"stdout.txt", stderr_path=target/"stderr.txt",
                receipt_path=target/"OWNER.json", qualification_seconds=180, cleanup_seconds=3)
            stdout, stderr = (target/"stdout.txt").read_bytes(), (target/"stderr.txt").read_bytes()
            row = {"module":module, "owner":owner, "stdout":pin(stdout), "stderr":pin(stderr)}
            report["calls"].append(row); save(out/"RESULT.json", report)
            if (owner.get("status") != "OWNED_PROCESS_COMPLETED" or owner.get("returncode") != 0
                    or owner.get("timed_out") or not owner.get("cleanup",{}).get("complete")
                    or not owner.get("cleanup",{}).get("observed_echild")):
                raise ValueError("actual Lean check failed: "+module)
            text = (stdout+stderr).decode("utf-8", "strict")
            if any(name in text for name in ("sorryAx", "Lean.ofReduceBool", "Lean.trustCompiler")):
                raise ValueError("proof depends on an excluded admission or native reduction axiom")
            if module == "HiaPrivateHeaderWord32":
                if not all("HiaPrivateHeaderWord32."+name in text for name in THEOREMS):
                    raise ValueError("complete theorem axiom reports are absent")
                report["axiom_report"] = stdout.decode("utf-8")
            artifact = work/(module+".olean")
            if not artifact.is_file() or not artifact.stat().st_size:
                raise ValueError("Lean did not produce its checked module")
            row["checked_module"] = capture(artifact)
        report["status"] = "MODEL_THEOREMS_CHECKED"
    except BaseException:
        failure = traceback.format_exc(); report["status"] = "FAIL"; report["error"] = failure
    finally:
        after, source_errors = {}, {}
        for name in SOURCE_PATHS:
            try:
                after[name] = capture(ROOT/name)
            except BaseException:
                source_errors[name] = traceback.format_exc()
        save(out/"SOURCE_AFTER.json", after)
        report["source_postflight_errors"] = source_errors
        report["source_unchanged"] = before is not None and before == after and not source_errors
        if not report["source_unchanged"]:
            report["status"] = "FAIL"
        try:
            checker_after = checker_files(checker_root)
            save(out/"CHECKER_AFTER.json", checker_after)
            report["checker_unchanged"] = checker_before is not None and checker_before == checker_after
        except BaseException:
            report["checker_unchanged"] = False
            report["checker_postflight_error"] = traceback.format_exc()
        if not report["checker_unchanged"]:
            report["status"] = "FAIL"
        report["elapsed_ns"] = time.monotonic_ns()-start
        save(out/"RESULT.json", report)
    print(json.dumps({"status":report["status"], "theorems":len(THEOREMS),
                      "source_head":report.get("source_head"), "elapsed_ns":report["elapsed_ns"]}))
    return 0 if report["status"] == "MODEL_THEOREMS_CHECKED" else 1

if __name__ == "__main__":
    raise SystemExit(main())
