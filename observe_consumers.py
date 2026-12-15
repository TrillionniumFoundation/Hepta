"""Exercise six explicit valid Core cases against the retained current native public proof facade.

This is a finite semantic consumer observation, not whole-language soundness,
machine-code refinement, release qualification or permission to execute Core.
It runs original product bytes; it does not build or substitute a checker.
"""
from pathlib import Path, PurePosixPath
from hashlib import sha1, sha256
import argparse, binascii, ctypes, importlib.util, io, json, os, platform, resource
import stat, struct, sys, time, traceback, zipfile

PRODUCTS = json.loads("{\"hia-native-call-proof\":{\"bytes\":3268627,\"sha256\":\"8794d27a8500c29ef48a5d7dac9b23744f633b65ba60ffda1a06154b4e9d416b\"},\"hia-native-scalar-proof\":{\"bytes\":3483371,\"sha256\":\"702d12b391a6d0083a68b533684bd04023caa0a216918e797401dc1ef674c642\"},\"hia-nominal-constructor\":{\"bytes\":6369993,\"sha256\":\"89f26a2bb68837872d47d4323aee5836d6eabc063f2baa6145026d487c33ed8b\"},\"hia-rank-public-proof.bin\":{\"bytes\":16538812,\"sha256\":\"4cf037d1aba3c66798fff91b42df2bf9f5c07d515825b54631f27ab986501056\"}}")
DATA_PINS = json.loads("{\"MEMBERS.json\":{\"bytes\":43995,\"sha256\":\"fe31ed442a53a962888c7736a9d6126408c0a89bccbf56277cdee4999de80ac8\",\"git_blob\":\"5786bf7e452ffd56faaf478f6e8f2c142fe55913\"},\"READBACK.json\":{\"bytes\":37377,\"sha256\":\"e262f82557f05e163bbff72cc1f0209d5e298caa7e8099edfaf9d43ff2ee26a2\",\"git_blob\":\"1744f82f692da69674196c9ab63b6b2d5c35077c\"},\"RETAINED_PRODUCTS.zip\":{\"bytes\":6341958,\"sha256\":\"97a3fc13774546a5953f54133210673c12c7adae1f4c3137e8f5b625798406d7\",\"git_blob\":\"3394292b839ebb1a97f0a5abf59ca2def62918af\"},\"original/RESULT.json\":{\"bytes\":25233,\"sha256\":\"0eca93f0f4d926a602185de5da926559c33fa6e8981c64179b7f086b27bc3e84\",\"git_blob\":\"cf1eee8c20bcd47c57972f45e598a469d7db226a\"},\"original/SOURCE_AFTER.json.gz\":{\"bytes\":1148576,\"sha256\":\"30c296f608ffeca54a1c9ef533705b5b5713df2589bf00b534690f0b6bf9c696\",\"git_blob\":\"9ab6d305c3733359bf224246274195b615fd6ce7\"},\"original/SOURCE_BEFORE.json.gz\":{\"bytes\":1148576,\"sha256\":\"30c296f608ffeca54a1c9ef533705b5b5713df2589bf00b534690f0b6bf9c696\",\"git_blob\":\"9ab6d305c3733359bf224246274195b615fd6ce7\"},\"original/construction-owner.json\":{\"bytes\":1438,\"sha256\":\"81465c1b6fc6a713090f556b51ffe246ddc10583bc9402690d2760faf2c577c2\",\"git_blob\":\"e0c70441cd3a2be238dec99befad8ce3fb232b11\"},\"original/construction-owner.json.request.json\":{\"bytes\":1577,\"sha256\":\"7fbe256bff1b344c62725f8d3a628374e57e9b59a9ad3e7ed3b9b0c3be078dc2\",\"git_blob\":\"d2405b5cec6e8517f7b147d6472354aa3d0b1420\"},\"original/construction/native-calls.json\":{\"bytes\":77149,\"sha256\":\"3f341ff1cb7eab12c7e975f08f2c09c79c0895fdf12fcb582727e7a9fda6c9ab\",\"git_blob\":\"47db0e89d2c248dd2d95bd4ce8e648c0ffe56321\"},\"original/construction/report.json\":{\"bytes\":202672,\"sha256\":\"33491bac260837ceb59d504a61d2b6414b553811b27305031439610d8567e0b3\",\"git_blob\":\"bb861ea96546b2012d7e55a4fe1b12d1486bbac8\"},\"retained/proof-images.frame.gz\":{\"bytes\":3497056,\"sha256\":\"d65abcc32d5a47c0e4ebd240e38430e213f83eaa05b6b697f9207adde6687899\",\"git_blob\":\"0ea3c907f6313ebe78f9ef5c83f4c81aca552920\"},\"retained/proof-sources.frame.gz\":{\"bytes\":1479371,\"sha256\":\"85c0249511ea9efe0340ed20a71aa8a1b40147c246d72284dc6e258b8d1baf08\",\"git_blob\":\"769db76485e62f85001321336ac87c75f01f76a5\"}}")
OWNER_PIN = {"bytes": 17601, "sha256": "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"}
SOURCE = "71c50a952343a709ffb2aab74631488ebd627a77"
FACADE = "hia-rank-public-proof.bin"
WHOLE_SECONDS = 180
REQUEST_SECONDS = 65
CLEANUP_SECONDS = 3
PROOF_TIMEOUT_MS = 2000

def require(ok, message):
    if not ok:
        raise ValueError(message)

def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}

def blob(raw):
    return sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()

def document(raw):
    def pairs(rows):
        out = {}
        for name, value in rows:
            require(name not in out, "duplicate JSON key")
            out[name] = value
        return out
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda name: (_ for _ in ()).throw(ValueError(name)))

def identity(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_uid, info.st_gid,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns]

def read_regular(path, maximum=64 << 20):
    path = Path(path)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and 0 <= before.st_size <= maximum, "ordinary bounded file required: " + str(path))
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, "rb") as stream:
        opened = os.fstat(stream.fileno())
        require(identity(opened) == identity(before), "input changed during open")
        raw = stream.read(maximum + 1)
        require(identity(os.fstat(stream.fileno())) == identity(opened), "input changed during read")
    after = path.lstat()
    require(identity(after) == identity(opened) and len(raw) == before.st_size,
            "complete ordinary read differs")
    return raw, {"physical": identity(after), **pin(raw), "git_blob": blob(raw)}

def create(path, raw, mode=0o400):
    path = Path(path)
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    actual, row = read_regular(path)
    require(actual == raw, "complete created file readback differs")
    return row

def parameter(name, typ="u8"):
    return {"name": name, "type": typ}

def operation(op, args=(), outputs=(), **attrs):
    return {"op": op, "args": list(args), "out": [parameter(x) for x in outputs], "attrs": attrs}

def function(name, params, operations, term):
    values = [parameter(x) for x in params]
    return {"name": name, "params": values, "returns": ["u8"], "effects": ["trap"],
            "entry": "entry", "blocks": [{"id": "entry", "params": values,
                "ops": operations, "term": term}]}

def module(*functions):
    return {"schema": "hepta.hia.program.v1", "module": "standalone_test", "functions": list(functions)}

def ret(name):
    return {"op": "ret", "values": [name]}

def cases():
    same = module(function("calculate", ["a", "z"], [], ret("a")))
    cancelled = module(function("calculate", ["a", "z"], [
        operation("int.add.wrap", ["a", "z"], ["sum"]),
        operation("int.sub.wrap", ["sum", "z"], ["answer"])], ret("answer")))
    def constant(value):
        return module(function("calculate", [], [operation("const", outputs=["answer"], value=value)],
                               ret("answer")))
    trapped = module(function("calculate", [], [], {"op": "trap", "code": "overflow"}))
    calls = module(
        function("helper", ["a", "z"], [operation("int.add.wrap", ["a", "z"], ["sum"])], ret("sum")),
        function("calculate", ["a", "z"],
                 [operation("call", ["a", "z"], ["answer"], function="helper")], ret("answer")))
    return [
        {"name": "scalar-identity-totality", "family": 1, "mode": 1, "before": same,
         "after": None, "expected": "proved"},
        {"name": "scalar-wrapping-cancellation", "family": 1, "mode": 2, "before": cancelled,
         "after": same, "expected": "proved"},
        {"name": "scalar-distinct-constants", "family": 1, "mode": 2, "before": constant(0),
         "after": constant(1), "expected": "disproved"},
        {"name": "scalar-explicit-trap-totality", "family": 1, "mode": 1, "before": trapped,
         "after": None, "expected": "disproved"},
        {"name": "direct-call-totality", "family": 2, "mode": 1, "before": calls,
         "after": None, "expected": "proved"},
        {"name": "direct-call-identity-equivalence", "family": 2, "mode": 2, "before": calls,
         "after": calls, "expected": "proved"},
    ]

def request(case):
    options = wire({"function": "calculate", "timeout_ms": PROOF_TIMEOUT_MS})
    before = wire(case["before"])
    after = b"" if case["after"] is None else wire(case["after"])
    frame = struct.pack("<16Q", int.from_bytes(b"HIAPPT01", "little"), case["family"], case["mode"],
                        len(options), len(before), len(after), 0, *([0] * 9))
    return frame + options + before + after, before, after

def check_reply(raw, case, before, after):
    require(64 <= len(raw) <= 1 << 20, "reply exceeds finite-case bound")
    words = struct.unpack_from("<8Q", raw)
    magic = b"HIAMVR01" if case["family"] == 1 else b"HIAMCR01"
    expected_status = 1 if case["expected"] == "proved" else 2
    require(words[0] == int.from_bytes(magic, "little") and words[1] == case["mode"]
            and words[2] == expected_status and words[3] == len(raw) - 64
            and words[5:] == (0, 0, 0), "typed reply header or expected verdict differs")
    value = document(raw[64:])
    schemas = {(1, 1): "hepta.hia.scalar-totality.v1",
               (1, 2): "hepta.hia.translation-validation.v1",
               (2, 1): "hepta.hia.scalar-call-totality.v1",
               (2, 2): "hepta.hia.scalar-call-validation.v1"}
    require(value["schema"] == schemas[case["family"], case["mode"]]
            and value["status"] == case["expected"] and value["function"] == "calculate",
            "public receipt subject or verdict differs")
    require(value["execution_authority"] is False
            and value["proof_scope_schema"] == "hepta.hia.scalar-proof-scope.v1",
            "receipt must retain its explicit non-execution proof scope")
    require(value["validator_sha256"] == PRODUCTS[FACADE]["sha256"]
            and value["checker"]["source_identity"] == {"native-closure.image.bin": PRODUCTS[FACADE]["sha256"]}
            and value["solver"]["identity"]["native_closure_sha256"] == PRODUCTS[FACADE]["sha256"],
            "receipt is not bound to the actual complete current facade")
    subject = value["subject"]
    require(subject["function"] == "calculate", "receipt subject selection differs")
    raw_fields = ("request_input_sha256",) if case["mode"] == 1 else (
        "before_request_input_sha256", "after_request_input_sha256")
    for key, original in zip(raw_fields, (before, after), strict=False):
        require(value[key] == sha256(original).hexdigest(), "exact original request input binding differs: " + key)
    claims = value["claims"]
    require(claims["canonical_core_reverified"] is True, "canonical Core was not reverified")
    for key in ("resource_bounds_proved", "backend_refinement_proved", "whole_language_soundness_proved",
                "global_optimality_proved", "encoder_refinement_machine_proved"):
        require(claims[key] is False, "finite proof overstates an unproved property: " + key)
    property_key = ("all_inputs_return_normally_proved" if case["mode"] == 1 else
                    "all_input_behavior_equivalence_proved" if case["family"] == 1 else
                    "all_input_return_and_first_trap_equivalence")
    require(claims[property_key] is (case["expected"] == "proved"), "stated mathematical property differs")
    obligations = {row["id"] for row in value["unproved_obligations"]}
    require({"checker_soundness", "core_to_machine", "abi_ffi_loading", "whole_language"} <= obligations,
            "explicit remaining proof obligations were lost")
    if case["expected"] == "disproved":
        require(isinstance(value["counterexample"], dict) and bool(value["counterexample"]),
                "disproof lacks an independently inspectable witness")
    return value

def native_case(image, frame):
    require(sys.platform == "linux" and platform.machine() in ("x86_64", "AMD64"), "native target differs")
    raw, _ = read_regular(image)
    require(pin(raw) == PRODUCTS[FACADE] and raw[:4] == b"\x7fELF", "actual facade bytes differ")
    frame_raw, frame_row = read_regular(frame, 32768)
    require(frame_raw[:8] == b"HIAPPT01", "finite native request differs")
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    libc = ctypes.CDLL(None, use_errno=True)
    require(libc.prctl(4, 0, 0, 0, 0) == 0, "core-dump policy unavailable")
    descriptor = os.open(frame, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    require(identity(os.fstat(descriptor)) == frame_row["physical"], "request changed before use")
    os.dup2(descriptor, 0, inheritable=True)
    if descriptor != 0:
        os.close(descriptor)
    os.execve(str(Path(image).absolute()), [str(Path(image).absolute())], dict(os.environ))

def observe(inputs, output):
    inputs, output = Path(inputs).absolute(), Path(output).absolute()
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    private = output / "private"
    private.mkdir(mode=0o700)
    start = time.monotonic()
    report = {"schema": "hepta.audit.current-public-proof-six-consumers.v1", "passed": False,
              "source": SOURCE, "product_original_run": 49445199045,
              "product_data_readback_run": 49448060152, "cases": [],
              "whole_seconds": WHOLE_SECONDS, "request_seconds": REQUEST_SECONDS,
              "native_proof_timeout_ms": PROOF_TIMEOUT_MS, "cleanup_seconds": CLEANUP_SECONDS,
              "construction_reexecuted": False, "historical_qualification_transferred": False,
              "whole_native_release_qualified": False, "whole_language_soundness_proved": False,
              "core_to_machine_refinement_proved": False, "execution_authority": False,
              "postflight_errors": []}
    captured = {}
    def take(path, expected=None):
        raw, row = read_regular(path)
        if expected is not None:
            require(pin(raw) == expected, "declared complete input differs: " + str(path))
        require(str(path) not in captured or captured[str(path)] == row, "captured input changed")
        captured[str(path)] = row
        return raw
    try:
        require(sys.platform == "linux" and platform.machine() in ("x86_64", "AMD64"), "native target differs")
        source_path = Path(__file__).resolve()
        take(source_path)
        owner_path = source_path.with_name("process_owner.py")
        take(owner_path, OWNER_PIN)
        for name, expected in DATA_PINS.items():
            raw = take(inputs / name, {key: expected[key] for key in ("bytes", "sha256")})
            require(blob(raw) == expected["git_blob"], "retained input Git identity differs")
        readback = document(take(inputs / "READBACK.json"))
        original = document(take(inputs / "original/RESULT.json"))
        require(readback["passed"] is True and readback["native_executed"] is False
                and readback["original_run"] == 49445199045
                and original["source_head"] == SOURCE and original["passed"] is True
                and original["inner_summary"]["products"] == [PRODUCTS, PRODUCTS],
                "actual complete product provenance differs")
        capsule = take(inputs / "RETAINED_PRODUCTS.zip")
        with zipfile.ZipFile(io.BytesIO(capsule)) as archive:
            infos = archive.infolist()
            require(len(infos) == 4 and {item.filename for item in infos} == set(PRODUCTS),
                    "complete retained product inventory differs")
            for item in infos:
                require(item.compress_type in (0, 8) and not (item.flag_bits & 1)
                        and stat.S_IFMT(item.external_attr >> 16) == stat.S_IFREG
                        and item.file_size == PRODUCTS[item.filename]["bytes"], "product kind or extent differs")
                raw = archive.read(item)
                require(pin(raw) == PRODUCTS[item.filename]
                        and (binascii.crc32(raw) & 0xffffffff) == item.CRC, "complete native product CRC or SHA differs")
                target = private / item.filename
                create(target, raw, 0o500)
                take(target, PRODUCTS[item.filename])
        spec = importlib.util.spec_from_file_location("fixed_hia_process_owner", owner_path)
        owner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(owner)
        require(owner.QUALIFICATION_SECONDS == 180 and owner.CLEANUP_SECONDS == 3,
                "original process and cleanup limits differ")
        affinity = os.sched_getaffinity(0)
        require(bool(affinity), "no available CPU")
        os.sched_setaffinity(0, {min(affinity)})
        os.nice(10)
        env = {"PATH": os.defpath, "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
               "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1", "PYTHONHASHSEED": "0",
               "TMPDIR": str(private)}
        native_start = time.monotonic()
        for case in cases():
            row = {key: case[key] for key in ("name", "family", "mode", "expected")}
            row.update(passed=False, status="NOT_STARTED")
            report["cases"].append(row)
            try:
                remaining = WHOLE_SECONDS - (time.monotonic() - native_start)
                require(remaining > 0, "finite consumer aggregate budget reached")
                frame, before, after = request(case)
                case_dir = private / case["name"]
                case_dir.mkdir(mode=0o700)
                request_path = case_dir / "request.bin"
                create(request_path, frame)
                take(request_path)
                create(case_dir / "before.json", before)
                if after:
                    create(case_dir / "after.json", after)
                row["request"] = pin(frame)
                row["before"] = pin(before)
                row["after"] = pin(after)
                row["status"] = "STARTED"
                owned = owner.run_owned(
                    [sys.executable, "-I", "-B", str(source_path), "--native-case",
                     str(private / FACADE), str(request_path)],
                    cwd=private, env=env, stdout_path=case_dir / "stdout.bin",
                    stderr_path=case_dir / "stderr.bin", receipt_path=case_dir / "owner.json",
                    qualification_seconds=min(REQUEST_SECONDS, remaining), cleanup_seconds=CLEANUP_SECONDS)
                row["owner"] = owned
                raw_out, _ = read_regular(case_dir / "stdout.bin", 1 << 20)
                raw_err, _ = read_regular(case_dir / "stderr.bin", 1 << 20)
                row["stdout"], row["stderr"] = pin(raw_out), pin(raw_err)
                require(owned["status"] == "OWNED_PROCESS_COMPLETED" and owned["returncode"] == 0
                        and owned["timed_out"] is False and owned["cleanup"]["complete"] is True
                        and owned["cleanup"]["observed_echild"] is True
                        and owned["cleanup"]["leader_reaped"] is True,
                        "native consumer or owned cleanup did not complete")
                require(raw_err == b"", "native consumer stderr is nonempty")
                value = check_reply(raw_out, case, before, after)
                row["receipt"] = pin(raw_out[64:])
                create(case_dir / "receipt.json", raw_out[64:])
                row.update(passed=True, status="PASS", reason=value.get("reason"))
            except BaseException:
                row.update(status="FAIL", error=traceback.format_exc())
                if "owner" in row and row["owner"].get("cleanup", {}).get("complete") is not True:
                    break
            finally:
                (output / "RESULT.json").write_bytes(wire(report))
        report["native_seconds"] = time.monotonic() - native_start
        require(len(report["cases"]) == 6 and all(row["passed"] for row in report["cases"]),
                "one or more explicit semantic consumers failed")
        require(report["native_seconds"] < WHOLE_SECONDS, "finite aggregate consumer bound exceeded")
        report["passed"] = True
    except BaseException:
        report["error"] = traceback.format_exc()
    finally:
        report["input_before"] = captured
        report["input_after"] = {}
        for path, before_row in captured.items():
            try:
                _, after_row = read_regular(path)
                report["input_after"][path] = after_row
                require(after_row == before_row, "complete input byte or physical identity changed")
            except BaseException:
                report["postflight_errors"].append({"path": path, "error": traceback.format_exc()})
        if report["postflight_errors"]:
            report["passed"] = False
        report["inputs_unchanged"] = not report["postflight_errors"]
        report["seconds"] = time.monotonic() - start
        report["cases_passed"] = sum(row["passed"] for row in report["cases"])
        (output / "RESULT.json").write_bytes(wire(report))
        print("HIA_CURRENT_PROOF_CONSUMERS " + json.dumps(report, sort_keys=True), flush=True)
    return 0 if report["passed"] else 1

if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--native-case":
        native_case(sys.argv[2], sys.argv[3])
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--inputs", required=True, type=Path)
        parser.add_argument("--output", required=True, type=Path)
        args = parser.parse_args()
        raise SystemExit(observe(args.inputs, args.output))
