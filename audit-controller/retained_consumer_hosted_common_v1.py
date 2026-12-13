"""Closed metadata helpers; no Hepta, native image, solver or device import."""
from __future__ import annotations
import base64, hashlib, json, os, platform, re, shutil, signal, stat, subprocess, sys, time
from pathlib import Path, PurePosixPath

REPOSITORY = "TrillionniumFoundation/Hepta"
BRANCH = "audit/retained-consumer-bd2-python-mode-a6095"
CONTROLLER_PARENT = "1e3c63583ff2166d003de70f60bd9fe431b63175"
BASE = "bd2e6a9bdb44a1a40f9eecb2eb55f3af7329c3ab"
BASE_TREE = "ac7b49753e4df6bd04a03503cbd3432778d7bce0"
AUTHORED_TREE = "e3465576b5e39077ec92d9f12ea087ebd6cd022f"
PRODUCER = "04874475c36ef4548f99bbb9c6948d3bc3e7c0a5"
PRODUCER_TREE = "146b81935adce50218282855464ccdf1cb8f92ec"
HEAD_TEXT = "ref: refs/heads/authoring/retained-bd2-consumer-a6095-v1\n"
CONTRACT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"
GENERATOR = "prepare_retained_consumer_contract_v1.py"
FILES = (
 ".github/workflows/hia-retained-consumer-metadata-a6095.yml",
 "audit-controller/metadata-plan.json",
 "audit-controller/method-manifest.json",
 "audit-controller/authored-input.json",
 "audit-controller/authored-source-inventory.json",
 "audit-controller/source-authority-paths.json",
 "audit-controller/retained_consumer_hosted_common_v1.py",
 "audit-controller/retained_consumer_hosted_prepare_v1.py",
 "audit-controller/retained_consumer_hosted_collect_v1.py",
 "audit-controller/prepare_retained_consumer_contract_v1.py",
)
AUTHORED = (
 ".github/workflows/hia-core.yml",
 "tests/test_hia_arm64_scalar_subjects.py",
 "tools/hia_arm64_scalar_subjects.py",
 "tools/hia_selfhost_contract.py",
 "tools/qualify_hia_android_arm64_scalar.py",
 "tools/qualify_hia_macos_arm64_scalar.py",
)
INPUTS = {
 "payload": ("authored-input.json", 408239, "4b92ec661dc2f188257cfc959bbcc4b2744af9bc2f50933b62e78fddb8421a02", "46cdcf93d86c04a614fd7f23c3519bf9178513b3"),
 "authored_inventory": ("authored-source-inventory.json", 542502, "cf3d057545d7cc1fd7e771fdf280c3a8857e56183263191e267e9cc6feb35a85", "03dfc0ee0fb2985d03ccb7582d6a24af23340c68"),
 "authority_paths": ("source-authority-paths.json", 45744, "85aa9548f1f7fc4f49af29810e2c56a2dbd87248f9c99fa540e24f28b6d26b6e", "7a25d6c352fa9633a566ee9a4d06913f9289589a"),
 "generation_method": (GENERATOR, 22098, "399fa07d49d8b1aaaf8e057d43bf8932c93c232482849f10f68df9ebb89fb4ca", "0576e61d19a70483d1d45782392278e86d1d44ed"),
}
START = time.monotonic()
DEADLINE = START + 90
OUT = None
COMMANDS = []
TOOL_OBSERVATIONS = []
os.umask(0o077)

def require(value, message):
    if not value: raise ValueError(message)

def remaining(limit=None):
    left = DEADLINE - time.monotonic()
    require(left > 0, "original metadata stage deadline expired")
    return left if limit is None else min(limit, left)

def pairs(values):
    out = {}
    for key, value in values:
        require(key not in out, "duplicate JSON key")
        out[key] = value
    return out

def parse(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
        parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))

def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()

def identity(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
        "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def safe(name):
    require(type(name) is str and name and "\0" not in name and "\\" not in name
        and "\n" not in name and "\r" not in name, "invalid relative path")
    path = PurePosixPath(name)
    require(not path.is_absolute() and path.as_posix() == name
        and all(p not in ("", ".", "..", ".git") for p in path.parts), "unsafe source path")
    return name

def signature(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
        info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)

def directory(path, own=True):
    path = Path(path)
    info = path.lstat()
    require(path.is_absolute() and path.resolve() == path and stat.S_ISDIR(info.st_mode)
        and not path.is_symlink() and (not own or info.st_uid == os.geteuid()),
        "ordinary absolute directory required")
    return path

def read(path, maximum=16 << 20, owner=None):
    remaining()
    path = Path(path)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
        and before.st_uid == (os.geteuid() if owner is None else owner)
        and not before.st_mode & 0o022 and before.st_size <= maximum,
        "owned bounded ordinary file required: " + str(path))
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC), "rb") as stream:
        require(signature(os.fstat(stream.fileno())) == signature(before), "open changed input")
        parts = []
        total = 0
        while True:
            remaining()
            block = stream.read(min(1 << 20, maximum + 1 - total))
            if not block: break
            parts.append(block); total += len(block)
            require(total <= maximum, "input limit exceeded")
        raw = b"".join(parts)
        require(signature(os.fstat(stream.fileno())) == signature(before)
            and total == before.st_size, "input changed during read")
    require(signature(path.lstat()) == signature(before), "input path changed")
    remaining()
    return raw, before

def reference(path, maximum=16 << 20):
    raw, _ = read(path, maximum)
    return {"path": str(path), **identity(raw)}

def original(row, maximum=16 << 20):
    require(type(row) is dict and set(row) == {"path", "bytes", "sha256", "git_blob"},
        "closed raw artifact reference required")
    raw, _ = read(row["path"], maximum)
    require(identity(raw) == {k: row[k] for k in ("bytes", "sha256", "git_blob")},
        "original reference changed")
    return raw

def create(path, raw, mode=0o600):
    path = Path(path); directory(path.parent)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    require(read(path)[0] == raw, "created file readback differs")

def mkdir(path):
    path = Path(path); directory(path.parent)
    path.mkdir(mode=0o700)
    return directory(path)

def all_names(root):
    root = directory(root)
    found = []
    for d, dirs, files in os.walk(root, followlinks=False):
        remaining()
        if Path(d) == root and ".git" in dirs: dirs.remove(".git")
        for name in dirs:
            child = Path(d) / name
            require(child.is_dir() and not child.is_symlink(), "source directory symlink")
        found.extend((Path(d) / name).relative_to(root).as_posix() for name in files)
    require(len(found) == len(set(found)), "duplicate path")
    return set(found)

def tree(rows):
    root = {}
    for name, row in rows.items():
        safe(name); node = root
        parts = name.split("/")
        for part in parts[:-1]:
            node = node.setdefault(part, {})
            require(type(node) is dict, "source directory/file collision")
        require(parts[-1] not in node, "tree collision")
        node[parts[-1]] = (row["mode"], row["git_blob"])
    def build(node):
        chunks = []
        for name, value in node.items():
            if type(value) is tuple:
                mode, digest = value; order = name.encode()
            else:
                mode, digest = "40000", build(value); order = (name + "/").encode()
            chunks.append((order, mode.encode() + b" " + name.encode() + b"\0" + bytes.fromhex(digest)))
        raw = b"".join(value for _, value in sorted(chunks))
        return hashlib.sha1(b"tree " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    return build(root)

def snapshot(root, expected):
    require(all_names(root) == set(expected), "actual complete source path set differs")
    rows = {}
    for path, pin in sorted(expected.items()):
        raw, info = read(root / path)
        row = {"mode": "100755" if info.st_mode & 0o111 else "100644",
            "size": len(raw), "sha256": identity(raw)["sha256"], "git_blob": identity(raw)["git_blob"]}
        require({k: row[k] for k in ("mode", "size", "git_blob")}
            == {k: pin[k] for k in ("mode", "size", "git_blob")}, "source bytes differ: " + path)
        if "sha256" in pin: require(row["sha256"] == pin["sha256"], "source SHA differs")
        rows[path] = row
    return rows

def git_metadata(root):
    directory(root / ".git")
    return {name: reference(root / ".git" / name, 4 << 20) for name in ("HEAD", "index")}

def same_git(root, expected):
    require(git_metadata(root) == expected, "live HEAD/index changed")

PREINSTALLED_TOOL_CLASS = "github-hosted-fixed-preinstalled-dependency.v1"
PREINSTALLED_TOOLS = {
    "python": ("/opt/hostedtoolcache/Python/3.14.10/x64/bin/python3.14", 16 << 20),
    "git": ("/usr/bin/git", 128 << 20),
}

def tool_stat(info):
    return {name: getattr(info, "st_" + name) for name in
        ("dev", "ino", "mode", "uid", "gid", "nlink", "size", "mtime_ns", "ctime_ns")}

def read_preinstalled_tool(invocation, kind, observations):
    # This shared dependency class does not change private input/evidence readers.
    # Positive hard-link counts are allowed only for these two exact resolved tools.
    row = {"kind": kind, "requested_path": str(invocation),
        "dependency_class": PREINSTALLED_TOOL_CLASS, "status": "STARTED"}
    observations.append(row)
    try:
        remaining()
        require(kind in PREINSTALLED_TOOLS, "fixed preinstalled tool kind required")
        expected, maximum = PREINSTALLED_TOOLS[kind]
        row.update(expected_resolved_path=expected, maximum_bytes=maximum,
            hard_link_policy="positive; shared preinstalled tool, not private single-link custody")
        requested = Path(invocation)
        require(requested.is_absolute(), "absolute preinstalled tool invocation required")
        path = requested.resolve(strict=True)
        row["resolved_path"] = str(path)
        require(str(path) == expected, "preinstalled tool resolved path is not allowlisted")
        before = path.lstat()
        row["before"] = tool_stat(before)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink >= 1
            and before.st_uid in (0, os.geteuid()) and before.st_mode & 0o111
            and not before.st_mode & 0o022 and 0 <= before.st_size <= maximum,
            "fixed preinstalled executable custody refused: " + str(path))
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            opened = os.fstat(fd); row["opened"] = tool_stat(opened)
            require(signature(opened) == signature(before), "preinstalled tool changed before open")
            chunks = []; total = 0
            while True:
                remaining()
                block = os.read(fd, min(1 << 20, maximum + 1 - total))
                if not block: break
                chunks.append(block); total += len(block)
                require(total <= maximum, "preinstalled tool byte limit")
            raw = b"".join(chunks)
            after = os.fstat(fd); row["after_fd"] = tool_stat(after)
            require(total == before.st_size and signature(after) == signature(before),
                "preinstalled tool changed during read")
        finally:
            os.close(fd)
        after_path = path.lstat(); row["after_path"] = tool_stat(after_path)
        require(signature(after_path) == signature(before)
            and requested.resolve(strict=True) == path, "preinstalled tool path changed")
        remaining()
        row.update(status="PASS", content={"bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()})
        return raw, before, path
    except BaseException as error:
        row.update(status="FAIL", error_type=type(error).__name__, error=str(error))
        raise

def tool(path, *, kind):
    raw, before, resolved = read_preinstalled_tool(path, kind, TOOL_OBSERVATIONS)
    return {"path": str(resolved), "kind": kind, "uid": before.st_uid,
        "dependency_class": PREINSTALLED_TOOL_CLASS, "stat": tool_stat(before), **identity(raw)}

def executable_unchanged(pin):
    require(tool(pin["path"], kind=pin["kind"]) == pin, "observed executable changed")

def command(argv, cwd, stdin=None, env=None, allow_stderr=False):
    remaining()
    timeout = min(30, remaining() - 3)
    require(timeout > 0 and OUT is not None, "metadata command and cleanup need original stage time")
    n = len(COMMANDS); started = time.monotonic()
    row = {"argv": argv, "command_seconds": 30, "effective_seconds": timeout,
        "cleanup_seconds": 3, "scope": "own process group and leader, no subreaper/ECHILD claim",
        "stdin": None if stdin is None else identity(stdin)}
    COMMANDS.append(row)
    proc = None; out = b""; err = b""; failure = None
    def keep(error):
        nonlocal out, err
        if error.output is not None: out = error.output
        if error.stderr is not None: err = error.stderr
    try:
        proc = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        try:
            out, err = proc.communicate(input=stdin, timeout=timeout)
        except subprocess.TimeoutExpired as error:
            keep(error); row["timed_out"] = True; raise
        require(proc.returncode == 0 and (allow_stderr or not err), "original metadata command failed")
        require(time.monotonic() - started <= timeout, "metadata command completed late")
        row.update(status="PASS", returncode=proc.returncode, timed_out=False)
    except BaseException as error:
        failure = error
        row.update(status="FAIL", error=type(error).__name__ + ": " + str(error))
        if proc is not None:
            cleanup_deadline = min(DEADLINE, time.monotonic() + 3)
            try: os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError: pass
            try:
                latest_out, latest_err = proc.communicate(timeout=max(0, min(1, cleanup_deadline-time.monotonic())))
                if latest_out is not None: out = latest_out
                if latest_err is not None: err = latest_err
            except subprocess.TimeoutExpired as error:
                keep(error)
                try: os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError: pass
                try:
                    latest_out, latest_err = proc.communicate(timeout=max(0, cleanup_deadline-time.monotonic()))
                    if latest_out is not None: out = latest_out
                    if latest_err is not None: err = latest_err
                except subprocess.TimeoutExpired as error:
                    keep(error); row["cleanup_incomplete"] = True
    finally:
        if proc is not None:
            row["leader_returncode"] = proc.poll()
            for stream in (proc.stdin, proc.stdout, proc.stderr):
                if stream is not None: stream.close()
        # Preserve any available original streams even on a late failure.
        for suffix, data in (("stdout", out), ("stderr", err)):
            path = OUT / ("command-%03d.%s" % (n, suffix))
            with path.open("xb") as stream: stream.write(data)
            row[suffix] = {"path": str(path), **identity(data)}
        row["elapsed_seconds"] = time.monotonic() - started
    if failure is not None: raise failure
    remaining()
    return out

def git(binary, root, args, index=None, stdin=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null",
        GIT_ATTR_NOSYSTEM="1", GIT_OPTIONAL_LOCKS="0", PYTHONDONTWRITEBYTECODE="1")
    if index is not None: env["GIT_INDEX_FILE"] = str(index)
    return command([binary, "-C", str(root), *args], root, stdin=stdin, env=env)

def stage_rows(raw):
    rows = {}
    for part in raw.split(b"\0"):
        if not part: continue
        fields, path = part.split(b"\t", 1)
        mode, digest, stage = fields.decode().split()
        path = safe(path.decode())
        require(stage == "0" and mode in ("100644", "100755")
            and re.fullmatch("[a-f0-9]{40}", digest) and path not in rows, "closed stage0 rows required")
        rows[path] = {"mode": mode, "git_blob": digest}
    return rows

def write_index(binary, root, rows, index=None):
    names = sorted(rows)
    # The fixed task copy supplies bytes. --no-filters excludes attribute transforms.
    results = git(binary, root, ["hash-object", "-w", "--no-filters", "--stdin-paths"],
        stdin="".join(name + "\n" for name in names).encode()).decode().splitlines()
    require(results == [rows[name]["git_blob"] for name in names], "actual raw object materialization differs")
    records = b"".join((rows[name]["mode"] + " " + rows[name]["git_blob"] + "\t" + name).encode() + b"\0" for name in names)
    git(binary, root, ["update-index", "-z", "--index-info"], index=index, stdin=records)
    stages = stage_rows(git(binary, root, ["ls-files", "--stage", "-z"], index=index))
    require(stages == {name: {"mode": row["mode"], "git_blob": row["git_blob"]} for name, row in rows.items()},
        "actual stage0 complete mapping differs")
    result = git(binary, root, ["write-tree"], index=index).decode().strip()
    require(result == tree(rows), "actual Git tree differs")
    return result

def observed_environment():
    require(os.environ.get("GITHUB_ACTIONS") == "true"
        and os.environ.get("GITHUB_REPOSITORY") == REPOSITORY
        and os.environ.get("GITHUB_REF") == "refs/heads/" + BRANCH
        and os.environ.get("GITHUB_EVENT_NAME") == "push", "genuine fixed hosted push required")
    require(platform.system() == "Linux" and platform.machine() == "x86_64"
        and os.environ.get("RUNNER_OS") == "Linux" and os.environ.get("RUNNER_ARCH") == "X64"
        and sys.version_info[:3] == (3, 14, 10) and sys.flags.isolated == 1
        and sys.dont_write_bytecode, "observed official Python3.14.10 hosted metadata required")
    require(not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") for k in os.environ),
        "ambient native selection refused")
    require(re.fullmatch("[a-f0-9]{40}", os.environ["GITHUB_SHA"])
        and os.environ["GITHUB_RUN_ID"].isdecimal()
        and os.environ["GITHUB_RUN_ATTEMPT"].isdecimal(), "actual workflow identity required")
    return {"kind": "github-actions-hosted", "repository": REPOSITORY,
        "run_id": os.environ["GITHUB_RUN_ID"], "run_attempt": os.environ["GITHUB_RUN_ATTEMPT"],
        "controller_commit": os.environ["GITHUB_SHA"], "controller_ref": os.environ["GITHUB_REF"],
        "platform": platform.platform(), "python_version": list(sys.version_info[:3]),
        "uid": os.geteuid(), "private_host_identity_inherited": False}

def task_path():
    return directory(Path(os.environ["RUNNER_TEMP"])) / (
        "hepta-retained-consumer-" + os.environ["GITHUB_RUN_ID"] + "-" + os.environ["GITHUB_RUN_ATTEMPT"])

def load_inputs(here):
    plan_raw, _ = read(here / "metadata-plan.json")
    plan = parse(plan_raw)
    require(plan["schema"] == "hepta.audit.retained-bd2-consumer-hosted-metadata-plan.v1"
        and plan["enabled"] is True and plan["status"] == "FINALIZED_FOR_ONE_METADATA_RUN",
        "metadata plan disabled")
    require(plan["repository"] == REPOSITORY and plan["branch"] == BRANCH
        and plan["controller_parent"] == CONTROLLER_PARENT
        and plan["consumer_parent"] == {"commit": BASE, "tree": BASE_TREE, "files": 3229, "bytes": 84710966}
        and plan["producer_source"] == {"commit": PRODUCER, "tree": PRODUCER_TREE, "files": 3214, "bytes": 83994755}
        and plan["authored_tree"] == {"sha": AUTHORED_TREE, "files": 3231, "bytes": 84782050, "generated_contract_pending": True},
        "fixed independent producer/consumer identities required")
    limit = {"whole_seconds": 90, "command_seconds": 30, "capture_cleanup_seconds": 3}
    require(plan["metadata_limits"] == {"prepare": limit, "official_generation": limit, "collection": limit,
        "workflow_supervision": {"timeout_seconds": 90, "kill_after_seconds": 3}},
        "unchanged declared metadata limits required")
    manifest_raw, _ = read(here / "method-manifest.json")
    manifest = parse(manifest_raw)
    require(manifest["schema"] == "hepta.audit.retained-bd2-hosted-methods.v1"
        and set(manifest["files"]) == set(FILES) - {"audit-controller/method-manifest.json"},
        "closed ten-file metadata controller required")
    controller = directory(here.parent)
    require(all_names(controller) == set(FILES), "controller full path set differs")
    files = {}
    for path, pin in manifest["files"].items():
        raw, info = read(controller / path)
        require(identity(raw) == {k: pin[k] for k in ("bytes", "sha256", "git_blob")}
            and ("100755" if info.st_mode & 0o111 else "100644") == pin["mode"], "controller file identity differs")
        files[path] = raw
    files["audit-controller/method-manifest.json"] = manifest_raw
    materials = {}
    for key, (name, size, sha, blob) in INPUTS.items():
        pin = {"bytes": size, "sha256": sha, "git_blob": blob}
        require(plan["inputs"][key] == pin and identity(files["audit-controller/" + name]) == pin,
            "exact original input differs")
        materials[key] = files["audit-controller/" + name]
    payload = parse(materials["payload"])
    expected = parse(materials["authored_inventory"])
    authority = parse(materials["authority_paths"])
    require(payload["consumer_parent"] == plan["consumer_parent"]
        and payload["producer_source"] == plan["producer_source"]
        and payload["authored_tree"] == plan["authored_tree"]
        and len(expected) == 3231 and tree(expected) == AUTHORED_TREE
        and sum(row["size"] for row in expected.values()) == 84782050, "authored source identity differs")
    require(len(payload["files"]) == 6 and set(r["path"] for r in payload["files"]) == set(AUTHORED),
        "exact six authored paths required")
    base = {name: dict(row) for name, row in expected.items()}
    for row in payload["files"]:
        raw = row["content"].encode()
        require(row["mode"] == "100644" and identity(raw) == row["after"]
            and expected[row["path"]] == {"mode": row["mode"], "size": len(raw), "git_blob": identity(raw)["git_blob"]},
            "exact authored content mismatch")
        if row["before"] is None: del base[row["path"]]
        else: base[row["path"]] = {"mode": row["mode"], "size": row["before"]["bytes"], "git_blob": row["before"]["git_blob"]}
    require(len(base) == 3229 and tree(base) == BASE_TREE and sum(r["size"] for r in base.values()) == 84710966,
        "full actual base tree derived from exact before map differs")
    require(len(authority) == 1033 and authority == sorted(set(authority))
        and all(name in expected for name in authority), "fixed authority path set differs")
    require(payload["derived_path"] == CONTRACT and payload["derived_after"] is None
        and payload["source_tests"]["ids"] == plan["source_ids"]
        and len(plan["source_ids"]) == len(set(plan["source_ids"])) == 8
        and plan["qualified"] is False and plan["source_controls_executed"] is False
        and all(plan[key] is None for key in ("final_generated_product_commit", "final_generated_product_tree",
            "producer_22_objects", "producer_worker_requests", "producer_six_owner_manifest_pins",
            "actual_macos_result", "actual_android_result")),
        "metadata cannot inherit qualification")
    return plan_raw, plan, manifest_raw, manifest, files, payload, base, expected, authority

def capacity(task):
    path = task / "capacity-probe"
    before_free = os.statvfs(task)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    initial = os.fstat(fd); allocated = 256 << 20; ok = False
    try:
        remaining(); os.posix_fallocate(fd, 0, allocated); os.fsync(fd); remaining()
        current = os.fstat(fd)
        require(current.st_size == allocated and current.st_uid == os.geteuid()
            and current.st_nlink == 1 and (current.st_dev, current.st_ino) == (initial.st_dev, initial.st_ino),
            "actual bounded allocation did not finish")
        ok = True
    finally:
        os.close(fd)
        final = path.lstat()
        require((final.st_dev, final.st_ino, final.st_uid, final.st_nlink)
            == (initial.st_dev, initial.st_ino, os.geteuid(), 1), "probe custody changed; refuse unrelated removal")
        path.unlink()
    require(ok and not path.exists(), "private allocation probe incomplete")
    return {"bytes": allocated, "allocated_and_released": True, "statvfs_available_before":
        before_free.f_bavail * before_free.f_frsize, "quota_generalization": False}

def github_output(name, value):
    require(re.fullmatch("[a-z_]+", name) and "\n" not in value and "\r" not in value,
        "one output field")
    path = Path(os.environ["GITHUB_OUTPUT"]); info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid() and info.st_nlink == 1,
        "actual owned GitHub output file")
    with path.open("a") as stream: stream.write(name + "=" + value + "\n"); stream.flush()
    remaining()
