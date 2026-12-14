"""Run the existing ordered HIA authors in one explicitly prepared source variant.

This preparation owner never changes a source domain or grants execution qualification.
The caller supplies a distinct checkout whose frozen initial tree already declares its
fixed installed profile and native or hosted source-contract domain.
"""
from __future__ import annotations
import argparse
import ast
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import time
import traceback

PROFILES = {
    "native-c703-v1": ("native", 237692, "5fa3f5dd168df0eb4c3017df5326d916da0983ccc70c9ad2f4d862bb9913ca68"),
    "agent-extended-v1": ("hosted", 330970, "ecbaecaa9cf622ce7a0c3513a8da9861998176f55c9c45a6bb82b7ff9c22cf29"),
}

def pin(raw: bytes) -> dict:
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def git_blob(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

DECLARED_NEW_OUTPUTS = (
    "examples/hia_bootstrap/selfhost_keyword_v2_table.hepta",
    "examples/hia_bootstrap/selfhost_keyword_v2_core.hepta",
    "examples/hia_bootstrap/selfhost_keyword_v2_bundle_packer.hepta",
)
REGISTRATION_INPUTS = (
    "tools/hia_selfhost_contract.py",
    "docs/HIA_NATIVE_SOURCE_AUTHORITY.json",
    "MANIFEST.in",
)

def checked_new_parent(source, relative):
    parent = source
    for part in Path(relative).parts[:-1]:
        parent = parent / part
        info = parent.lstat()
        if not stat.S_ISDIR(info.st_mode) or parent.is_symlink():
            raise ValueError("new generated output parent is not an owned source directory")

def admit_new_outputs(source, tracked):
    """Read declarations as data; never import a producer or manufacture an output."""
    tracked_names = {row["path"] for row in tracked}
    raw = {name: (source / name).read_bytes() for name in REGISTRATION_INPUTS}
    syntax = ast.parse(raw[REGISTRATION_INPUTS[0]])
    declarations = {}
    for node in syntax.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    declarations.setdefault(target.id, []).append(node.value)
    def literal_paths(name, active=()):
        if name in active or len(declarations.get(name, ())) != 1:
            raise ValueError("source-file tuple reference is cyclic, missing or redefined")
        node = declarations[name][0]
        if not isinstance(node, ast.Tuple):
            raise ValueError("source-file declaration is not a literal path tuple")
        values = []
        for item in node.elts:
            if isinstance(item, ast.Constant) and type(item.value) is str:
                values.append(item.value)
            elif isinstance(item, ast.Starred) and isinstance(item.value, ast.Name):
                values.extend(literal_paths(item.value.id, active + (name,)))
            else:
                raise ValueError("source-file declaration contains executable syntax")
        return tuple(values)
    hosted = literal_paths("SOURCE_FILES")
    native = json.loads(raw[REGISTRATION_INPUTS[1]])
    if (type(native) is not dict or set(native) != {"schema", "paths"}
            or native["schema"] != "hepta.hia.native-source-authority.v1"
            or type(native["paths"]) is not list or len(native["paths"]) != 1913
            or any(type(name) is not str for name in native["paths"])
            or len(set(native["paths"])) != 1913):
        raise ValueError("reviewed 1913-path native source domain differs")
    manifest = raw[REGISTRATION_INPUTS[2]].decode("utf-8").splitlines()
    for relative in DECLARED_NEW_OUTPUTS:
        checked_new_parent(source, relative)
        if relative in tracked_names or os.path.lexists(source / relative):
            raise ValueError("new generated output must be absent before its normal producer: " + relative)
        if (relative not in hosted or native["paths"].count(relative) != 1
                or manifest.count("include " + relative) != 1):
            raise ValueError("new generated output is not declared in all three source domains: " + relative)
    return {"paths": list(DECLARED_NEW_OUTPUTS), "native_authority_paths": 1913,
            "registration_inputs": {name: pin(value) for name, value in raw.items()},
            "all_outputs_initially_absent": True, "producer": "selfhost_keyword_modules",
            "expected_original_author_ordinal": 49, "outputs_preseeded": False}

def capture_new_outputs(source, untracked, admission, output):
    """Capture only the three already declared outputs of the original normal author."""
    names = [name.decode("utf-8") for name in untracked.split(b"\0") if name]
    if len(names) != len(DECLARED_NEW_OUTPUTS) or set(names) != set(DECLARED_NEW_OUTPUTS):
        raise ValueError("normal generated additions differ from the exact three declared paths: "
                         + repr(sorted(names)))
    if admission["paths"] != list(DECLARED_NEW_OUTPUTS):
        raise ValueError("declared generation admission changed")
    for name, expected in admission["registration_inputs"].items():
        if pin((source / name).read_bytes()) != expected:
            raise ValueError("normal author changed its source-registration input: " + name)
    rows = []
    for relative in DECLARED_NEW_OUTPUTS:
        checked_new_parent(source, relative)
        path = source / relative
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as stream:
            before = os.fstat(stream.fileno())
            if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                    or before.st_mode & 0o111 or not 0 < before.st_size <= (1 << 20)):
                raise ValueError("normal generated output type, mode, links or original size bound differs")
            raw = stream.read()
            after = os.fstat(stream.fileno())
        physical = path.lstat()
        identity = lambda info: (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
                                 info.st_size, info.st_mtime_ns, info.st_ctime_ns)
        if (identity(before) != identity(after) or identity(after) != identity(physical)
                or len(raw) != before.st_size):
            raise ValueError("normal generated output changed during its full byte capture")
        copy = output / "normal-generated-new" / relative
        copy.parent.mkdir(parents=True, exist_ok=True)
        with copy.open("xb") as stream:
            stream.write(raw)
        if copy.read_bytes() != raw or path.read_bytes() != raw:
            raise ValueError("normal generated output or preserved original copy differs")
        rows.append({"path": relative, "mode": "100644", "head_git_blob": None,
                     "actual_git_blob": git_blob(raw), **pin(raw),
                     "physical_mode": stat.S_IMODE(before.st_mode),
                     "physical_links": before.st_nlink,
                     "normal_generated": True, "producer": "selfhost_keyword_modules",
                     "original_author_ordinal": 49,
                     "preserved_original": copy.relative_to(output).as_posix()})
    return sorted(rows, key=lambda row: row["path"])

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--source-head", required=True)
    parser.add_argument("--source-tree", required=True)
    parser.add_argument("--composition-parent", required=True)
    parser.add_argument("--profile", choices=tuple(PROFILES), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    output = args.output
    if not output.is_absolute() or output.exists():
        raise ValueError("a new absolute preparation evidence directory is required")
    if source == output or source in output.parents:
        raise ValueError("preparation evidence must be outside the source")
    if any(p.is_symlink() for p in (args.source, *args.source.parents, output, *output.parents)):
        raise ValueError("preparation paths must have no symbolic-link components")
    for value in (args.source_head, args.source_tree, args.composition_parent):
        if re.fullmatch("[0-9a-f]{40}", value) is None:
            raise ValueError("exact public Git objects are required")
    output.mkdir(mode=0o700)
    started = time.monotonic()
    env = os.environ.copy()
    for name in ("PYTHONPATH", "PYTHONHOME"):
        env.pop(name, None)
    env.update(PYTHONDONTWRITEBYTECODE="1", GIT_OPTIONAL_LOCKS="0",
               GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    report = {
        "schema": "hepta.hia.fixed-profile-full-authoring.v2",
        "driver_revision": 4,
        "status": "RUNNING", "source": str(source), "source_head": args.source_head,
        "source_tree": args.source_tree, "composition_parent": args.composition_parent,
        "profile": args.profile, "source_domain": PROFILES[args.profile][0],
        "generation_only": True, "source_contract_generated": False,
        "execution_qualification": False, "historical_qualification_transferred": False,
        "profile_switched_in_existing_installation": False,
        "limits": {"preparation_command_seconds": 180, "term_wait_seconds": 3,
                   "kill_wait_seconds": 3, "maximum_cleanup_wait_seconds": 6,
                   "overall_preparation_seconds": 2700, "qualification_budgets_modified": False},
        "python": {"executable": sys.executable, "version": sys.version},
        "calls": [],
    }
    def save():
        (output / "RESULT.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    def run(label, argv):
        left = 2700 - (time.monotonic() - started)
        if left <= 0:
            raise TimeoutError("normal author preparation overall budget exhausted")
        limit = min(180, left)
        number = len(report["calls"])
        stem = f"{number:03d}-{label}"
        stdout, stderr = output / (stem + ".stdout"), output / (stem + ".stderr")
        begin = time.monotonic()
        timed = False
        with stdout.open("xb") as out, stderr.open("xb") as err:
            process = subprocess.Popen(argv, cwd=source, env=env, stdout=out,
                                       stderr=err, start_new_session=True)
            try:
                result = process.wait(timeout=limit)
            except subprocess.TimeoutExpired:
                timed = True
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    result = process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    result = process.wait(timeout=3)
        row = {"label": label, "argv": argv, "cwd": str(source), "returncode": result,
               "timed_out": timed, "wall_seconds": time.monotonic() - begin,
               "deadline_seconds": limit,
               "stdout": {"path": stdout.name, **pin(stdout.read_bytes())},
               "stderr": {"path": stderr.name, **pin(stderr.read_bytes())}}
        report["calls"].append(row)
        save()
        print(json.dumps(row, sort_keys=True), flush=True)
        if timed or result:
            raise RuntimeError("normal authoring command failed: " + label)
        return stdout.read_bytes()
    def git(*argv):
        return run("git-" + argv[0].replace("/", "-"), ["/usr/bin/git", *argv])
    def source_map(listing, *, require_frozen):
        rows = []
        for entry in listing.split(b"\0"):
            if not entry:
                continue
            meta, name = entry.split(b"\t", 1)
            mode, kind, blob = meta.decode("ascii").split()
            path = Path(name.decode("utf-8"))
            if kind != "blob" or mode not in ("100644", "100755") or path.is_absolute() or ".." in path.parts:
                raise ValueError("unsupported tracked source member")
            physical = source / path
            info = physical.lstat()
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                    or bool(info.st_mode & 0o111) != (mode == "100755")):
                raise ValueError("tracked source physical type or mode differs: " + str(path))
            raw = physical.read_bytes()
            actual_blob = git_blob(raw)
            if require_frozen and actual_blob != blob:
                raise ValueError("tracked source differs before generation: " + str(path))
            rows.append({"path": path.as_posix(), "mode": mode, "head_git_blob": blob,
                         "actual_git_blob": actual_blob, **pin(raw)})
        rows.sort(key=lambda row: row["path"])
        return rows
    def save_map(name, rows):
        raw = (json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()
        (output / name).write_bytes(raw)
        return {"path": name, "files": len(rows), **pin(raw)}
    def check_profile():
        profile = source / "docs/HIA_AGENT_NATIVE_CONTRACT_PROFILE.json"
        raw = profile.read_bytes()
        expected = {"schema": "hepta.hia.agent.installed-contract-profile.v1",
                    "profile": args.profile, "catalog_sha256": PROFILES[args.profile][2]}
        if raw != (json.dumps(expected, sort_keys=True, separators=(",", ":")) + "\n").encode():
            raise ValueError("fixed profile does not match the already prepared source")
        catalog = (source / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes()
        if (len(catalog), hashlib.sha256(catalog).hexdigest()) != PROFILES[args.profile][1:]:
            raise ValueError("fixed catalog does not match the selected declared profile")
        return {"profile": pin(raw), "catalog": pin(catalog)}
    try:
        affinity = sorted(os.sched_getaffinity(0))
        choices = [cpu for cpu in affinity if cpu not in (28, 29, 30, 31)]
        if not choices:
            raise ValueError("no separate authoring CPU is available")
        cpu = 24 if 24 in choices else choices[0]
        os.sched_setaffinity(0, {cpu})
        report["affinity"] = [cpu]
        report["jsonschema"] = importlib.metadata.version("jsonschema")
        if report["jsonschema"] != "4.26.0":
            raise ValueError("the reviewed schema comparison dependency differs")
        if git("rev-parse", "HEAD").decode().strip() != args.source_head:
            raise ValueError("initial prepared source HEAD differs")
        if git("rev-parse", "HEAD^{tree}").decode().strip() != args.source_tree:
            raise ValueError("initial prepared source tree differs")
        if git("status", "--porcelain"):
            raise ValueError("initial prepared source is not clean")
        if git("ls-files", "--others", "-z"):
            raise ValueError("initial prepared source has undeclared files")
        initial_index = git("ls-files", "--stage", "-z")
        commit_raw = git("cat-file", "commit", "HEAD")
        if hashlib.sha1(b"commit " + str(len(commit_raw)).encode() + b"\0" + commit_raw).hexdigest() != args.source_head:
            raise ValueError("complete initial Git commit bytes differ")
        parents = [line[7:].decode("ascii") for line in commit_raw.split(b"\n\n", 1)[0].splitlines()
                   if line.startswith(b"parent ")]
        if args.profile == "native-c703-v1":
            if args.source_head != args.composition_parent:
                raise ValueError("native preparation must start at the reviewed composition")
        elif args.source_head == args.composition_parent or args.composition_parent not in parents:
            raise ValueError("hosted preparation must directly descend from the reviewed composition")
        report["initial_commit"] = {"git_commit": args.source_head, "parents": parents, **pin(commit_raw)}
        report["initial_index"] = pin(initial_index)
        listing = git("ls-tree", "-r", "-z", "--full-tree", "HEAD")
        before = source_map(listing, require_frozen=True)
        report["source_before"] = save_map("source-before.json", before)
        report["declared_new_outputs"] = admit_new_outputs(source, before)
        report["fixed_profile_before"] = check_profile()
        contract_path = source / "docs/HIA_SELFHOST_CORE_SUPPORT.json"
        contract_raw = contract_path.read_bytes()
        contract = json.loads(contract_raw)
        roles = contract["source_identity"]["roles"]
        if args.profile == "agent-extended-v1":
            if roles.get("seed_entry") != "tools/qualify_hia_selfhost.py:build_seed" or "authoring_authority" in roles:
                raise ValueError("extended preparation must already declare its hosted source domain")
        elif "authoring_authority" not in roles:
            raise ValueError("native preparation must already declare its native source domain")
        report["initial_source_contract"] = pin(contract_raw)
        workflow = (source / ".github/workflows/hia-core.yml").read_text()
        sequences = [value.strip().split() for value in re.findall(r"for component in ([^\n]+); do", workflow)]
        if len(sequences) != 2 or sequences[0] != sequences[1] or len(sequences[0]) != 144 or len(set(sequences[0])) != 144:
            raise ValueError("complete reviewed author sequence differs")
        components = sequences[0]
        if any(re.fullmatch("[a-z0-9_]+", value) is None for value in components):
            raise ValueError("unexpected author module name")
        if components[48] != "selfhost_keyword_modules":
            raise ValueError("the declared output producer is not original author 49")
        report["ordered_authors"] = components
        run("fixed-catalog", [sys.executable, "-B", "-m", "tools.generate_hia_agent_native_contract",
                               "--contract-profile", args.profile])
        report["fixed_profile_after_normal_catalog"] = check_profile()
        for component in components:
            run("author-" + component, [sys.executable, "-B", "-m", "tools.generate_hia_" + component])
            if component == "selfhost_keyword_modules":
                produced = capture_new_outputs(source, git("ls-files", "--others", "-z"),
                    report["declared_new_outputs"], output / "author-049")
                report["new_outputs_after_author49"] = {
                    "artifact_root": "author-049", "files": produced}
                save()
        run("language-inventory", [sys.executable, "-B", "tests/test_hia_selfhost_language_coverage.py",
                                   "--generate-inventory"])
        report["fixed_profile_after_authors"] = check_profile()
        if contract_path.read_bytes() != contract_raw:
            raise ValueError("source contract changed before its separate original contract producer")
        if git("rev-parse", "HEAD").decode().strip() != args.source_head or \
                git("rev-parse", "HEAD^{tree}").decode().strip() != args.source_tree:
            raise ValueError("an author changed the prepared source HEAD or tree")
        final_index = git("ls-files", "--stage", "-z")
        report["final_index"] = pin(final_index)
        if final_index != initial_index:
            raise ValueError("an author changed the prepared source index")
        untracked = git("ls-files", "--others", "-z")
        report["untracked_paths_after"] = [
            name.decode("utf-8") for name in untracked.split(b"\0") if name]
        additions = capture_new_outputs(source, untracked, report["declared_new_outputs"], output)
        report["added_normal_generated_sources"] = additions
        original_additions = report["new_outputs_after_author49"]["files"]
        if additions != original_additions:
            raise ValueError("a later author changed the original author49 output or physical metadata")
        after = source_map(listing, require_frozen=False)
        report["source_after_tracked"] = save_map("source-after-tracked.json", after)
        combined = sorted(after + additions, key=lambda row: row["path"])
        report["source_after"] = save_map("source-after.json", combined)
        report["source_inventory_counts"] = {"initial_tracked": len(before),
            "final_tracked": len(after), "normal_declared_additions": len(additions),
            "final_full_source": len(combined), "git_index_changed": False}
        before_by_path = {row["path"]: row for row in before}
        changed = [row for row in after if row["actual_git_blob"] != before_by_path[row["path"]]["actual_git_blob"]]
        if any(row["path"].endswith((".py", ".rs", ".toml", ".yml", ".yaml", ".S", ".c", ".h"))
               or row["path"] in ("MANIFEST.in",) for row in changed):
            raise ValueError("normal authors changed an implementation or workflow input")
        report["changed_tracked_sources"] = changed
        report["git_status_after"] = git("status", "--porcelain").decode()
        report["git_diff_stat"] = git("diff", "--stat").decode()
        report["status"] = "NORMAL_AUTHORING_PASS"
    except BaseException:
        report["status"] = "FAIL"
        report["error"] = traceback.format_exc()
        raise
    finally:
        report["wall_seconds"] = time.monotonic() - started
        save()
        print(json.dumps({key: report[key] for key in ("status", "profile", "source_head", "wall_seconds",
              "execution_qualification", "source_contract_generated")}, sort_keys=True), flush=True)

if __name__ == "__main__":
    main()
