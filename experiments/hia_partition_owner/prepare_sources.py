"""Copy the fixed experimental sources and authoring inputs; execute nothing.

This data-only preparer does not replace full source/tool admission, the
original bounded process owner, or any qualification request.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat

BASE_HEAD = "2f8e55e77fb12ba8011dd49affb3422886b31520"
BASE_TREE = "5ca068aa936afaef4c99228b78e44cd280f50dd7"
ASSETS = {
    "author_candidate.py": (5608, "a47e395683bd92ddff32564d41f9f10561707da56791cc15a351af32710cdc26"),
    "partition_owner_source.py": (10276, "6ce8875387842b5f88cac3587758201f90dfd3f325064065bb65da95bc88794c"),
    "partition_owner_candidate.hepta": (46843, "6ca093dc26d296dbc602e11cb8923ae6e29fda92d5a5a9d1673947771addf4ec"),
    "construction.core.json": (119589, "2e07da93fdc5d105062345d5f81d8c1b4932b227aeedde548efe3cd6e26b193d"),
    "partition_host_audit.py": (14955, "c8a2f77841938589670e83fd3a9fd9b59e221894983f7e775b4e35660ea49eb4"),
    "host_phase.py": (18635, "5fa786ce52f5557762fae8714202325d5070b00e7c9aa0f293236ba42538ccdd"),
    "native_child.py": (12728, "b0afa50a690dfbf1e2a1daf70593764167e669e1455613500e45383e901b5e0d"),
    "selected-model-cases.json": (602440, "6e2214642eeb4513b192424cab38501ee67c2d49f12388faa87c5be30639e4e9"),
}
BASE_INPUTS = {
    "tools/generate_hia_selfhost.py": (94443, "0d8893ed02a036aaf44e12c40f6cb0170247a676f37a57d9eca3da39f8f229be"),
    "hepta/hia_agent_assembly.py": (38179, "2c7c2a62ec3a118f7118bc586adc6dd53ce38c9a51f7997548a0f887c9b6f2a7"),
    "experiments/hia_word64_consumers/word64_consumer_partition.py": (5306, "3b511a8915caf256356096c86c379998b99adf9178e278eb3766aa5f44ae17af"),
    "experiments/hia_compiler_owners_modular/owner_partition.py": (9480, "a214621b113fb9f7156a16f97ea1ebbd067afc02692a5d1349609039a37bb4c8"),
    "experiments/hia_word64_consumers/word64_partition_binding.py": (3041, "46281df13e1bc8aea3efb0b46e9d2843a80f478a6f2d449a7c01b449c542e1ae"),
    "experiments/hia_word64_consumers/word64_workspace_protocol.py": (14201, "34b1c5484eeec1e9367186532218f9eeb936522266d3a628160d25861bdabd1a"),
}
AUTHORING_INPUTS = ("tools/generate_hia_selfhost.py", "hepta/hia_agent_assembly.py")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def read_exact(path, expected):
    require(path.is_absolute() and path.resolve(strict=True) == path, "unaliased absolute input required")
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_uid == os.geteuid()
                and before.st_nlink == 1 and not before.st_mode & 0o022
                and before.st_size == expected[0], "fixed owned regular input required")
        chunks, total = [], 0
        while True:
            part = os.read(fd, 65536)
            if not part:
                break
            chunks.append(part)
            total += len(part)
            require(total <= expected[0], "input grew")
        raw = b"".join(chunks)
        require(len(raw) == expected[0] and hashlib.sha256(raw).hexdigest() == expected[1], "input bytes differ")
        require(identity(before) == identity(os.fstat(fd)) == identity(path.lstat()), "input identity changed")
        return raw, identity(before)
    finally:
        os.close(fd)


def directory(path, expected=None):
    require(path.is_absolute() and path.resolve(strict=True) == path, "unaliased output directory required")
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        info = os.fstat(fd)
        require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
                and stat.S_IMODE(info.st_mode) == 0o700, "private output directory required")
        key = (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid)
        require(expected is None or key == expected, "output directory changed")
        require((path.lstat().st_dev, path.lstat().st_ino) == key[:2], "output directory replaced")
        return fd, key
    except BaseException:
        os.close(fd)
        raise


def save(path, raw, directories):
    parent_fd, _ = directory(path.parent, directories[path.parent])
    try:
        fd = os.open(path.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                     0o600, dir_fd=parent_fd)
        try:
            at = 0
            while at < len(raw):
                count = os.write(fd, raw[at:at + 65536])
                require(count > 0, "incomplete preparation write")
                at += count
            os.fsync(fd)
        finally:
            os.close(fd)
        os.fsync(parent_fd)
    finally:
        os.close(parent_fd)


def prepare(repo, output):
    sources = Path(__file__).absolute().parent
    require(repo.resolve(strict=True) == repo and repo.is_dir(), "unaliased existing source root required")
    require(output.is_absolute() and output.parent.resolve(strict=True) == output.parent
            and not output.is_relative_to(repo) and not output.is_relative_to(sources),
            "fresh output must be outside both source trees")
    require(not os.path.lexists(output), "output already exists; no reuse or overwrite")
    all_inputs = [(sources / name, pin) for name, pin in ASSETS.items()]
    all_inputs += [(repo / name, pin) for name, pin in BASE_INPUTS.items()]
    snapshots = {path: (pin, *read_exact(path, pin)) for path, pin in all_inputs}
    # No output exists until every fixed input has been admitted as data.
    output.mkdir(mode=0o700)
    directories = {}
    for relative in ("", "authoring", "authoring/inputs", "authoring/inputs/tools",
                     "authoring/inputs/hepta", "assets"):
        path = output / relative if relative else output
        if relative:
            path.mkdir(mode=0o700)
        fd, key = directory(path)
        os.close(fd)
        directories[path] = key
    copies = []
    for name, pin in ASSETS.items():
        relative = ("authoring/" if name in ("author_candidate.py", "partition_owner_source.py") else "assets/") + name
        save(output / relative, snapshots[sources / name][1], directories)
        copies.append({"path": relative, "bytes": pin[0], "sha256": pin[1]})
    for name in AUTHORING_INPUTS:
        pin = BASE_INPUTS[name]
        relative = "authoring/inputs/" + name
        save(output / relative, snapshots[repo / name][1], directories)
        copies.append({"path": relative, "bytes": pin[0], "sha256": pin[1]})
    for path, (pin, raw, before) in snapshots.items():
        after_raw, after = read_exact(path, pin)
        require(after_raw == raw and after == before, "source changed during preparation")
    result = {
        "schema": "hia.partition-owner.source-materialization.v1",
        "status": "SOURCE_INPUTS_PREPARED_NOT_EXECUTED", "ready": False,
        "reference_base_head": BASE_HEAD, "reference_base_tree": BASE_TREE,
        "original_files_checked": len(BASE_INPUTS), "experiment_files_checked": len(ASSETS),
        "complete_source_guard_performed": False, "tool_admission_performed": False,
        "new_native_calls": 0, "new_vm_calls": 0, "files": copies,
        "required_before_execution": ["fresh complete source and tool admission",
                                      "fixed B3 input and original bounded-owner protocol",
                                      "separately reviewed and authorized execution request"],
    }
    save(output / "PREPARATION.json", (json.dumps(result,sort_keys=True,indent=2)+"\n").encode(), directories)
    for path, key in directories.items():
        fd, _ = directory(path, key)
        os.fsync(fd)
        os.close(fd)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = prepare(args.repo.absolute(), args.output.absolute())
    print(json.dumps({"status": result["status"], "ready": False, "copied_files": len(result["files"])},sort_keys=True))


if __name__ == "__main__":
    main()
