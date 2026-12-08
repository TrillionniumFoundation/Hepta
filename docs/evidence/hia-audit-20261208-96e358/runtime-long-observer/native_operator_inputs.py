"""Complete, ordinary-file inputs for the final native/Rust operator.

This reader supplies observations in an owned Linux checkout. It is not an
isolation boundary against a privileged actor and makes no absolute-safety claim.
The generic JSON, byte-hashing and FD reader functions are copied unchanged from
the reviewed 8e610466 release observer; source identity is the exact public tuple.
"""
from pathlib import Path, PurePosixPath
import hashlib
import json
import os
import stat
import time


SOURCES = {
    "runtime": {
        "commit": "45b28f2bdd87757f03ad1c78db82964402064398",
        "tree": "8f39d4fba6594f6b6a818e1aef865242d73eaf28",
        "parents": ["512bf0a9fde9e97ba3b1c1f97e42f3481b6dbab8",
                    "69b34953bc4fd3bedc2170374a993df08c2fad69"],
        "files": 30976, "bytes": 1222398886,
    },
    "source": {
        "commit": "e8be82adc12824b0193fb544a5d74f2df086263f",
        "tree": "9066107abda9c24d7692c366d7be6c3a5fbab9c6",
        "parents": ["e7b6c509119027c7d52e5535572a7960104dd9ae"],
        "files": 9324, "bytes": 600281197,
    },
    "distribution": {
        "commit": "4ef0a2d360187b0ff05ed23257e071ff2ee25305",
        "tree": "094e7bd9a8a12a75df110fc4195bd55a16bc3371",
        "parents": ["e8be82adc12824b0193fb544a5d74f2df086263f"],
        "files": 9324, "bytes": 600281253,
    },
}
FINAL_TUPLES = {
    ".github/hia-common-source-tuple.json":
        (764, "793cad8925bca45d2475300ab0fe83e55e0ac76adfb1415c1b7627d2d18402e0"),
    ".github/hia-current-native-candidate.json":
        (375, "d98d4d6b5aa36628ba270476001730986d8d96e8eb2ee0697a2c30ae46034212"),
}
WORKSPACE = {
    "manifest.json": (1622, "8da24775019dad00721a9c875a373e73983cce35136e28ff08a3f1ce37db4ca0"),
    "baseline.json": (15916, "8d3b8a40bd0f37d241b3361a8c5430d28c3c457eb33ffc513a82929eef2b94ef"),
    "candidate.json": (1544, "063414371216aa9b72273decbe80b92a37ccc3b01f50b08f61bfb3cb5d688218"),
    "invalid-admission.json": (1544, "6118c86e62dfbfdeb3ffca60bc8c7632003ee81ef9edc3f692fa38cf5ca30b4f"),
    "unresolved-import.json": (1551, "92d163d095379db30283bd3f702dfc995532b42012d15304f45ffede5b21fb94"),
    "workload.json": (23165, "92200ada4e8c593bb512a9a29a2c3feddb21424b7809d7ed0d7bc0565575dfd3"),
}
WORKSPACE_DIRECTORY = "tests/fixtures/hia_current_native_workspace"
CATALOG = (233995, "faa057a2318d88a0b4cd296f3eaf315c3a1dbbfd98909dc63c8bfa78a8398e74")
PROTOCOL_FILES = {
    ".github/workflows/hia-current-rust-native-campaign.yml":
        (12064, "170a6095b7ed3c888bb25b67655ca2b63f58fb92016599aabf534f10c01eb2b1"),
    "tests/hia_current_native_campaign.py":
        (18456, "6c8214a82618cace8505a62d3768df4d55c0c7ef928a91ae0d3eec168862ac75"),
    "tests/hia_current_rust_native_campaign.py":
        (23439, "84075d9fdb3fabfe175f4a22a0bc0746215d21eeb4d77c339102e56d88b281c8"),
    "tests/hia_current_native_acceptance.py":
        (64073, "2eff41f7c61786df0eeee62233c4c5302eb1c30ec098031b3d02fa38b27254fa"),
    "tests/hia_current_native_lifecycle.py":
        (68459, "4f1d7526ef9c0e55591b19b4494d755e5575c62a82e7501783a500cda79bb59c"),
    "tests/hia_current_rust_native_acceptance.py":
        (36505, "36f7ecddb03475a081d1ab6dbc8ee6205a043934ecefbed62522739515c1d8ef"),
    "tests/hia_current_native_workspace.py":
        (22021, "4e4b722837b05c6f00bad94dae7ba49269dbd49210befd0188c8040ac5c60bff"),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def strict_pairs(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, "duplicate JSON key: " + key)
        value[key] = item
    return value


def strict_json(raw):
    return json.loads(raw, object_pairs_hook=strict_pairs,
                      parse_constant=lambda item: (_ for _ in ()).throw(
                          ValueError("non-finite JSON: " + item)))


def digest_bytes(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def stamp(value):
    return [value.st_dev, value.st_ino, value.st_mode, value.st_uid,
            value.st_gid, value.st_nlink, value.st_size,
            value.st_mtime_ns, value.st_ctime_ns]


def check_time(deadline):
    if time.monotonic() >= deadline:
        raise TimeoutError("active observation deadline expired")


def read_regular(path, *, deadline, collect=False, expected_size=None):
    """Hash complete ordinary file bytes and retain before/after path identity."""
    check_time(deadline)
    descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    chunks = []
    with os.fdopen(descriptor, "rb") as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
                "input must be a single-link regular file: " + str(path))
        if expected_size is not None:
            require(before.st_size == expected_size, "file size differs: " + str(path))
        sha256 = hashlib.sha256()
        blob = hashlib.sha1(b"blob " + str(before.st_size).encode() + b"\0")
        count = 0
        while True:
            check_time(deadline)
            raw = stream.read(1024 * 1024)
            if not raw:
                break
            count += len(raw)
            require(count <= before.st_size, "file grew during read: " + str(path))
            sha256.update(raw)
            blob.update(raw)
            if collect:
                chunks.append(raw)
        after = os.fstat(stream.fileno())
    require(count == before.st_size, "file shortened during read: " + str(path))
    require(stamp(before) == stamp(after) == stamp(path.lstat()),
            "file changed during complete read: " + str(path))
    check_time(deadline)
    record = {"bytes": count, "sha256": sha256.hexdigest(),
              "git_blob": blob.hexdigest(), "physical_mode": stat.S_IMODE(before.st_mode),
              "physical": stamp(before)}
    return record, b"".join(chunks) if collect else None


def safe_relative(name):
    require(isinstance(name, str) and name and "\0" not in name and "\\" not in name,
            "invalid relative path")
    path = PurePosixPath(name)
    require(not path.is_absolute() and path.as_posix() == name
            and all(part not in ("", ".", "..") for part in path.parts),
            "unsafe relative path: " + name)
    return name


def canonical(path):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path,
            "input is not an existing canonical path: " + str(path))
    return path


def content(record):
    return {key: record[key] for key in ("bytes", "sha256")}


def require_pin(record, expected, label):
    require(content(record) == {key: expected[key] for key in ("bytes", "sha256")},
            "complete input differs: " + label)


def parse_tree(raw, *, staged=False):
    result = {}
    for item in raw.split(b"\0"):
        if not item:
            continue
        metadata, raw_name = item.split(b"\t", 1)
        pieces = metadata.decode().split()
        require(len(pieces) == 3, "Git source entry does not have three fields")
        if staged:
            mode, blob, stage = pieces
            require(stage == "0", "source has an unmerged index entry")
        else:
            mode, kind, blob = pieces
            require(kind == "blob", "source has a non-blob entry")
        name = safe_relative(raw_name.decode())
        require(mode in ("100644", "100755") and name not in result,
                "unsupported mode or duplicate source path")
        result[name] = {"mode": mode, "git_blob": blob}
    return result


def capture_files(root, expected, tree, *, deadline, prepared_physical=True):
    root = canonical(root)
    records, directories = {}, {}
    for name in sorted(expected):
        check_time(deadline)
        safe_relative(name)
        path = root / name
        parent = path.parent
        while parent not in directories:
            require(parent == root or root in parent.parents, "source escaped checkout")
            info = parent.lstat()
            require(stat.S_ISDIR(info.st_mode), "source parent is not an ordinary directory")
            directories[parent] = stamp(info)
            if parent == root:
                break
            parent = parent.parent
        prior = expected[name]
        record, _ = read_regular(path, deadline=deadline, expected_size=prior["bytes"])
        require_pin(record, prior, name)
        require(record["git_blob"] == prior["git_blob"] == tree[name]["git_blob"]
                and prior["mode"] == tree[name]["mode"]
                and record["physical_mode"] == int(tree[name]["mode"][-3:], 8),
                "complete source bytes or Git/physical mode differ: " + name)
        if prepared_physical:
            now = record["physical"]
            require([now[0], now[1], now[6], now[2], now[5], now[7], now[8]] == prior["physical"],
                    "source differs from its actual prepared physical capture: " + name)
        records[name] = record
    for path, prior in directories.items():
        check_time(deadline)
        require(stamp(path.lstat()) == prior, "source directory changed during read: " + str(path))
    return records


def capture_source(label, root, expected, *, git, deadline):
    fixed = SOURCES[label]
    root = canonical(root)
    require(len(expected) == fixed["files"] and sum(row["bytes"] for row in expected.values()) == fixed["bytes"],
            "complete source map denominator differs: " + label)
    head = git(label + "-head", root, ["rev-parse", "HEAD", "HEAD^{tree}"], deadline)
    require(head.decode().splitlines() == [fixed["commit"], fixed["tree"]], "source HEAD/tree differs")
    commit = git(label + "-commit", root, ["cat-file", "commit", "HEAD"], deadline)
    require(hashlib.sha1(b"commit " + str(len(commit)).encode() + b"\0" + commit).hexdigest() == fixed["commit"],
            "complete raw commit object differs")
    header = commit.split(b"\n\n", 1)[0].decode().splitlines()
    require([line[5:] for line in header if line.startswith("tree ")] == [fixed["tree"]]
            and [line[7:] for line in header if line.startswith("parent ")] == fixed["parents"],
            "complete raw commit tree/parents differ; shallow parent views are not accepted")
    raw_tree = git(label + "-tree", root, ["ls-tree", "-rz", "HEAD"], deadline)
    raw_index = git(label + "-stage", root, ["ls-files", "--stage", "-z"], deadline)
    tree, staged = parse_tree(raw_tree), parse_tree(raw_index, staged=True)
    require(set(tree) == set(expected) and staged == tree, "complete path/mode/blob/stage source domain differs")
    records = capture_files(root, expected, tree, deadline=deadline)
    require(not git(label + "-status", root, ["status", "--porcelain", "--untracked-files=all"], deadline).strip(),
            "source has tracked modifications or unignored extra inputs")
    # Git may legally refresh its raw index stat cache. Exact staged bytes/mode
    # membership above is required; the raw cache's inode/mtime is not authority.
    return {"identity": fixed, "raw_commit": digest_bytes(commit), "tree_listing": digest_bytes(raw_tree),
            "staged_listing": digest_bytes(raw_index), "files": records}


def source_reread_without_commands(label, root, expected, previous, *, deadline):
    """Last full source byte sweep after every subprocess-based observer."""
    tree = {name: {key: row[key] for key in ("mode", "git_blob")} for name, row in expected.items()}
    records = capture_files(root, expected, tree, deadline=deadline)
    require(records == previous["files"], "terminal no-command full source sweep changed: " + label)
    return {"files": len(records), "bytes": sum(row["bytes"] for row in records.values()),
            "complete_bytes_modes_and_physical_identities_equal": True}


def require_fixed_runtime_inputs(expected):
    wanted = dict(PROTOCOL_FILES)
    wanted.update(FINAL_TUPLES)
    wanted.update({WORKSPACE_DIRECTORY + "/" + name: value for name, value in WORKSPACE.items()})
    for name, (size, digest) in wanted.items():
        require(expected[name]["bytes"] == size and expected[name]["sha256"] == digest,
                "fixed current protocol, tuple or workspace file differs: " + name)


def workspace_capture(root, expected, *, deadline):
    result = {}
    for name, (size, digest) in WORKSPACE.items():
        relative = WORKSPACE_DIRECTORY + "/" + name
        path = root / relative
        row, raw = read_regular(path, deadline=deadline, expected_size=size,
                                collect=name == "manifest.json")
        require(row["sha256"] == digest, "frozen workspace payload differs")
        physical = row["physical"]
        result[relative] = {"path": str(path), "bytes": size, "sha256": digest,
                            "physical": [physical[i] for i in (0, 1, 2, 3, 5, 6, 7, 8)]}
        if raw is not None:
            manifest = strict_json(raw)
            require(set(manifest["inputs"]) == {name.removesuffix(".json") for name in WORKSPACE
                                                if name != "manifest.json"}, "workspace payload set differs")
            for label, declared in manifest["inputs"].items():
                filename = label + ".json"
                count, sha256 = WORKSPACE[filename]
                require(declared == {"path": WORKSPACE_DIRECTORY + "/" + filename,
                                     "bytes": count, "sha256": sha256},
                        "complete fixed workspace manifest member differs")
    return result
