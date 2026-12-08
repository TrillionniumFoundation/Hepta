#!/usr/bin/env python3
"""Project a verified thirteen-file delivery's provenance into portable manifests.

The original export, construction records and native products remain inputs.
This separate publication step grants no cold, delivery or execution qualification.
Repository references and derivation-evidence references retain distinct roots.
The private report and the two original manifests must be retained privately;
only the thirteen files below output/delivery are the portable publication.
"""
from __future__ import annotations

import argparse
import copy
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import re
import stat
import subprocess


BOOTSTRAP = "native/bootstrap/linux-x86_64/manifest.json"
FRONTEND = "native/frontend/linux-x86_64/manifest.json"
ROOT_NAMES = (
    "hia-seed-assembly", "hia-seed-projector", "hia-seed-backend",
    "hia-seed-filter-pack", "hia-cold-qualification-driver",
    "hia-independent-subprocess", "hia-cold-process-owner", "hia-cold-build",
)
PRODUCT_NAMES = ("hia-native-distribution", "hia-subprocess-wheel")
MEMBERS = tuple(sorted((BOOTSTRAP, FRONTEND,
    "native/frontend/linux-x86_64/sources.hiasxm",
    *("native/bootstrap/linux-x86_64/bin/" + name for name in ROOT_NAMES),
    *("native/frontend/linux-x86_64/bin/" + name for name in PRODUCT_NAMES))))
PROJECTION = "publication_projection"
SCHEMA = "hepta.hia.portable-delivery-provenance.v1"
PROGRAM = "tools/project_hia_native_delivery.py"
REFERENCES = (
    (("construction", "reports", "construction", "path"), "derivation", "build/qualification.json"),
    (("construction", "reports", "preparation", "path"), "derivation", "preparation/report.json"),
    (("construction", "reports", "preseed", "path"), "derivation", "preseed/report.json"),
    (("current_owner_root_derivation", "authoring_inputs", "tools/generate_hia_cold_replay_owner.py", "path"), "repository", "tools/generate_hia_cold_replay_owner.py"),
    (("current_owner_root_derivation", "authoring_inputs", "tools/hia_cold_owner_source_root.py", "path"), "repository", "tools/hia_cold_owner_source_root.py"),
    (("current_owner_root_derivation", "authoring_inputs", "tools/hia_cold_replay_owner_syscalls.S", "path"), "repository", "tools/hia_cold_replay_owner_syscalls.S"),
    (("current_owner_root_derivation", "native_packer", "path"), "derivation", "preseed/products/cold_replay_owner_packer-v1.tool"),
    (("current_owner_root_derivation", "reference_capsule", "path"), "derivation", "preseed/products/current-process-owner-capsule.bin"),
    (("current_root_derivation", "independent_reference_author", "path"), "repository", "tools/generate_hia_cold_qualification_driver.py"),
    (("current_root_derivation", "native_packer", "path"), "derivation", "preseed/products/cold_qualification_driver_packer-v1.tool"),
)
PATH_ROOTS = {
    "repository": "Repository root at the declared source commit and tree.",
    "derivation": "Original source-derivation output root; these are retained evidence artifacts, not repository files.",
}


def need(value, message):
    if not value:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def content_pin(row):
    need(type(row) is dict and type(row.get("bytes")) is int and row["bytes"] >= 0
         and type(row.get("sha256")) is str and re.fullmatch("[0-9a-f]{64}", row["sha256"]),
         "invalid complete content pin")
    return {key: row[key] for key in ("bytes", "sha256")}


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=True, allow_nan=False) + "\n").encode()


def unique(raw):
    def pairs(items):
        out = {}
        for key, value in items:
            need(key not in out, "duplicate JSON key: " + key)
            out[key] = value
        return out
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")))


def pointer(tokens):
    # A JSON Pointer fragment is a document location, never an absolute file path.
    return "#/" + "/".join(part.replace("~", "~0").replace("/", "~1") for part in tokens)


def located(document, tokens):
    current = document
    for part in tokens:
        need(type(current) is dict and part in current, "missing exact provenance location: " + pointer(tokens))
        current = current[part]
    return current


def replace(document, tokens, value):
    row = located(document, tokens[:-1])
    need(type(row) is dict and tokens[-1] in row, "missing provenance field")
    row[tokens[-1]] = value


def absolute_locations(value, tokens=()):
    found = set()
    if type(value) is dict:
        for name, child in value.items():
            found.update(absolute_locations(child, (*tokens, name)))
    elif type(value) is list:
        for index, child in enumerate(value):
            found.update(absolute_locations(child, (*tokens, str(index))))
    elif type(value) is str:
        if value.startswith(("/", "file:")) or re.match(r"^[A-Za-z]:[\\/]", value) or "/home/" in value or "/var/tmp/" in value:
            found.add(tokens)
    return found


def path_locations(value, tokens=()):
    found = set()
    if type(value) is dict:
        for name, child in value.items():
            if name == "path" or name.endswith("_path"):
                found.add((*tokens, name))
            found.update(path_locations(child, (*tokens, name)))
    elif type(value) is list:
        for index, child in enumerate(value):
            found.update(path_locations(child, (*tokens, str(index))))
    return found


def stamp(value):
    return tuple(getattr(value, key) for key in
                 ("st_dev", "st_ino", "st_mode", "st_nlink", "st_uid", "st_gid", "st_size", "st_mtime_ns", "st_ctime_ns"))


def physical(path, *, directory=False):
    path = Path(path)
    need(path.is_absolute() and ".." not in path.parts, "path must be absolute and nonredirected")
    for parent in path.parents:
        need(stat.S_ISDIR(parent.lstat().st_mode), "non-directory or redirected ancestor")
    if directory:
        need(stat.S_ISDIR(path.lstat().st_mode), "input root is not a physical directory")
    return path


class Capture:
    def __init__(self):
        self.rows = {}

    def read(self, path, expected=None, maximum=67108864):
        path = physical(path)
        before = path.lstat()
        need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
             and 0 <= before.st_size <= maximum, "input is not a bounded single regular file")
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
        try:
            opened = os.fstat(fd)
            need(stat.S_ISREG(opened.st_mode) and opened.st_nlink == 1
                 and 0 <= opened.st_size <= maximum and stamp(opened) == stamp(before),
                 "opened input differs from its bounded regular-file identity")
            with os.fdopen(os.dup(fd), "rb") as stream:
                raw = stream.read(maximum + 1)
            after = os.fstat(fd)
        finally:
            os.close(fd)
        need(stamp(before) == stamp(opened) == stamp(after) == stamp(path.lstat())
             and len(raw) == before.st_size, "input changed during capture")
        row = {"path": str(path), **pin(raw), "mode": stat.S_IMODE(before.st_mode), "identity": stamp(before)}
        if expected is not None:
            need(pin(raw) == content_pin(expected), "complete input bytes differ: " + str(path))
        if str(path) in self.rows:
            need(self.rows[str(path)] == row, "input changed between captures")
        self.rows[str(path)] = row
        return raw

    def verify(self):
        for name, expected in list(self.rows.items()):
            self.read(Path(name), expected)


def git(source, *args):
    return subprocess.check_output(["/usr/bin/git", "--no-replace-objects", *args], cwd=source,
                                   env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0"), timeout=30)


def identity(source):
    head, tree = git(source, "rev-parse", "HEAD", "HEAD^{tree}").decode().splitlines()
    status = git(source, "status", "--porcelain=v1", "--untracked-files=no").decode()
    need(re.fullmatch("[0-9a-f]{40}", head) and re.fullmatch("[0-9a-f]{40}", tree) and not status,
         "source identity is not a clean fixed Git tree")
    return {"head": head, "tree": tree, "tracked_status": status}


def source_file(source, head, name, raw):
    entry = git(source, "ls-tree", "-z", head, "--", name).split(b"\0")
    need(len(entry) == 2 and not entry[1], "repository reference is not one exact Git entry")
    meta, actual_name = entry[0].split(b"\t", 1)
    mode, kind, blob = meta.decode().split()
    actual_blob = sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    need(actual_name.decode() == name and kind == "blob" and mode in ("100644", "100755")
         and actual_blob == blob, "repository reference differs from its complete Git blob")
    need(stat.S_IMODE((source / name).lstat().st_mode) == (0o755 if mode == "100755" else 0o644),
         "repository reference mode differs")
    return {"git_blob": blob, "git_mode": mode}


def project_documents(bootstrap_raw, frontend_raw, bases, references, program, delivery):
    bootstrap, frontend = unique(bootstrap_raw), unique(frontend_raw)
    need(encoded(bootstrap) == bootstrap_raw and encoded(frontend) == frontend_raw,
         "original manifests must retain their producer's complete canonical bytes")
    need(PROJECTION not in bootstrap and PROJECTION not in frontend, "delivery already has a publication projection")
    bootstrap_paths = {tokens for tokens, _, _ in REFERENCES} | {
        ("executables", name, "path") for name in ROOT_NAMES} | {("current_root_derivation", "source_path")}
    frontend_paths = {("executables", name, "path") for name in PRODUCT_NAMES} | {("source_manifest", "path")}
    need(path_locations(bootstrap) == bootstrap_paths and path_locations(frontend) == frontend_paths,
         "unknown or missing provenance path field")
    need(absolute_locations(bootstrap) == {tokens for tokens, _, _ in REFERENCES}
         and not absolute_locations(frontend), "unknown or missing absolute provenance location")
    need(frontend["bootstrap"]["manifest"] == pin(bootstrap_raw), "frontend does not bind the complete original bootstrap manifest")
    need(type(references) is list and len(references) == len(REFERENCES), "incomplete reference admission")
    for entry, (tokens, base, relative) in zip(references, REFERENCES, strict=True):
        need(entry["pointer"] == pointer(tokens) and entry["root"] == base and entry["path"] == relative
             and entry["content"] == content_pin(located(bootstrap, tokens[:-1])), "reference admission differs")
        need(type(located(bootstrap, tokens)) is str and located(bootstrap, tokens) == str(bases[base] / relative),
             "provenance path is outside its exact declared root")
        replace(bootstrap, tokens, relative)
    bootstrap[PROJECTION] = {"schema": SCHEMA, "program": program, "original_manifest": pin(bootstrap_raw),
        "original_delivery_manifest": delivery, "source": copy.deepcopy(bootstrap["source"]),
        "path_roots": PATH_ROOTS, "references": references,
        "native_execution_performed": False, "qualification_transferred": False}
    projected_bootstrap = encoded(bootstrap)
    frontend["bootstrap"]["manifest"] = pin(projected_bootstrap)
    frontend[PROJECTION] = {"schema": SCHEMA, "program": program, "original_manifest": pin(frontend_raw),
        "original_delivery_manifest": delivery, "source": copy.deepcopy(bootstrap["source"]),
        "original_bootstrap_manifest": pin(bootstrap_raw), "projected_bootstrap_manifest": pin(projected_bootstrap),
        "native_execution_performed": False, "qualification_transferred": False}
    projected_frontend = encoded(frontend)
    need(not absolute_locations(bootstrap) and not absolute_locations(frontend), "portable projection still contains an absolute reference")
    restored = restore_documents(projected_bootstrap, projected_frontend, bases)
    need(restored == (bootstrap_raw, frontend_raw), "complete inverse differs from original manifest bytes")
    return projected_bootstrap, projected_frontend


def restore_documents(bootstrap_raw, frontend_raw, bases):
    bootstrap, frontend = unique(bootstrap_raw), unique(frontend_raw)
    need(encoded(bootstrap) == bootstrap_raw and encoded(frontend) == frontend_raw, "projected manifest bytes are not canonical")
    b = bootstrap.pop(PROJECTION)
    f = frontend.pop(PROJECTION)
    need(type(b) is dict and set(b) == {"schema", "program", "original_manifest", "original_delivery_manifest", "source", "path_roots", "references", "native_execution_performed", "qualification_transferred"}, "unknown bootstrap projection field")
    need(type(f) is dict and set(f) == {"schema", "program", "original_manifest", "original_delivery_manifest", "source", "original_bootstrap_manifest", "projected_bootstrap_manifest", "native_execution_performed", "qualification_transferred"}, "unknown frontend projection field")
    need(b["schema"] == f["schema"] == SCHEMA and b["program"] == f["program"]
         and b["original_delivery_manifest"] == f["original_delivery_manifest"]
         and b["source"] == f["source"] == bootstrap["source"] and b["path_roots"] == PATH_ROOTS,
         "projection identity or path roots differ")
    need(all(row[key] is False for row in (b, f) for key in ("native_execution_performed", "qualification_transferred")),
         "projection cannot grant native or qualification authority")
    need(type(b["references"]) is list and len(b["references"]) == len(REFERENCES), "inverse reference inventory differs")
    for entry, (tokens, base, relative) in zip(b["references"], REFERENCES, strict=True):
        keys = {"pointer", "root", "path", "content"} | ({"git_blob", "git_mode"} if base == "repository" else set())
        need(type(entry) is dict and set(entry) == keys and entry["pointer"] == pointer(tokens)
             and entry["root"] == base and entry["path"] == relative
             and entry["content"] == content_pin(located(bootstrap, tokens[:-1]))
             and located(bootstrap, tokens) == relative, "inverse reference mapping differs")
        replace(bootstrap, tokens, str(bases[base] / relative))
    original_bootstrap = encoded(bootstrap)
    need(pin(original_bootstrap) == b["original_manifest"] == f["original_bootstrap_manifest"], "inverse bootstrap bytes differ")
    need(frontend["bootstrap"]["manifest"] == f["projected_bootstrap_manifest"] == pin(bootstrap_raw),
         "projected frontend bootstrap binding differs")
    frontend["bootstrap"]["manifest"] = pin(original_bootstrap)
    original_frontend = encoded(frontend)
    need(pin(original_frontend) == f["original_manifest"], "inverse frontend bytes differ")
    return original_bootstrap, original_frontend


def project(source, derivation, delivery_root, manifest_path, manifest_sha256, output):
    source, derivation, delivery_root = (physical(p, directory=True) for p in (source, derivation, delivery_root))
    output = physical(output)
    need(not output.exists() and not output.is_symlink(), "projection output already exists")
    for root in (source, derivation, delivery_root):
        need(not output.is_relative_to(root) and not root.is_relative_to(output), "projection output overlaps an input root")
    capture = Capture()
    original_manifest = capture.read(manifest_path, maximum=1048576)
    need(sha256(original_manifest).hexdigest() == manifest_sha256, "original delivery manifest pin differs")
    delivery = unique(original_manifest)
    need(delivery["schema"] == "hepta.hia.native-source-derivation-delivery.v1"
         and delivery["passed"] is True and delivery["source_derivation_only"] is True
         and all(delivery[key] is False for key in ("whole_cold_qualified", "whole_native_delivery_qualified", "historical_qualification_reused", "production_authority_changed")),
         "original delivery scope or qualification flags differ")
    before = identity(source)
    need(delivery["source"] == before and set(delivery["files"]) == set(MEMBERS), "original delivery source or thirteen-member inventory differs")
    paths, directories = set(), set()
    expected_directories = {parent.as_posix() for name in MEMBERS for parent in Path(name).parents if parent != Path(".")}
    for path in delivery_root.rglob("*"):
        mode = path.lstat().st_mode
        relative = path.relative_to(delivery_root).as_posix()
        if stat.S_ISDIR(mode):
            directories.add(relative)
        else:
            need(stat.S_ISREG(mode), "physical delivery contains a symlink or special file")
            paths.add(relative)
    need(paths == set(MEMBERS) and directories == expected_directories, "physical delivery inventory differs")
    members = {}
    for name in MEMBERS:
        row = delivery["files"][name]
        raw = capture.read(delivery_root / name, row)
        need(capture.rows[str(delivery_root / name)]["mode"] == row["mode"], "delivery member mode differs")
        need(row["mode"] == (0o500 if "/bin/" in name else 0o400)
             and row["git_mode"] == ("100755" if "/bin/" in name else "100644")
             and sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["git_blob"],
             "delivery member Git identity or mode differs")
        members[name] = raw
    bootstrap = unique(members[BOOTSTRAP])
    need(bootstrap["source"] == {"repository": "TrillionniumFoundation/Hepta", "commit": before["head"], "tree": before["tree"]},
         "bootstrap construction source differs")
    bases = {"repository": source, "derivation": derivation}
    references = []
    for tokens, base, name in REFERENCES:
        row = located(bootstrap, tokens[:-1])
        need(type(located(bootstrap, tokens)) is str and located(bootstrap, tokens) == str(bases[base] / name), "unknown original reference path")
        raw = capture.read(bases[base] / name, row)
        record = {"pointer": pointer(tokens), "root": base, "path": name, "content": pin(raw)}
        if base == "repository":
            record.update(source_file(source, before["head"], name, raw))
        references.append(record)
    program = {"path": PROGRAM, **pin(capture.read(Path(__file__).absolute()))}
    b, f = project_documents(members[BOOTSTRAP], members[FRONTEND], bases, references, program, pin(original_manifest))
    projected = dict(members)
    projected[BOOTSTRAP], projected[FRONTEND] = b, f
    need(all(projected[name] == members[name] for name in MEMBERS if name not in (BOOTSTRAP, FRONTEND)), "nonmanifest product changed")
    capture.verify()
    need(identity(source) == before, "source changed before portable publication")
    output.mkdir(mode=0o700)
    published = output / "delivery"
    published.mkdir(mode=0o700)
    rows = {}
    for name, raw in projected.items():
        path = published / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(raw)
        path.chmod(delivery["files"][name]["mode"])
        need(capture.read(path, pin(raw)) == raw and capture.rows[str(path)]["mode"] == delivery["files"][name]["mode"], "projected file readback differs")
        rows[name] = {**pin(raw), "mode": delivery["files"][name]["mode"], "git_mode": delivery["files"][name]["git_mode"],
                      "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
    for label, raw in (("bootstrap", members[BOOTSTRAP]), ("frontend", members[FRONTEND])):
        path = output / ("original-" + label + "-manifest.private.json")
        path.write_bytes(raw)
        path.chmod(0o400)
    report = {"schema": SCHEMA, "passed": True, "scope": "PORTABLE_PUBLICATION_PROJECTION_ONLY", "program": program,
        "source": before, "original_delivery_manifest": pin(original_manifest),
        "original_manifests": {BOOTSTRAP: pin(members[BOOTSTRAP]), FRONTEND: pin(members[FRONTEND])},
        "files": rows, "references": references,
        "inverse_roots_private": {name: str(path) for name, path in bases.items()},
        "complete_inverse_bytes_equal": True, "all_eleven_other_members_bytes_modes_equal": True,
        "all_original_fields_and_flag_types_retained": True,
        "native_execution_performed": False, "qualification_transferred": False,
        "capture_private": capture.rows}
    capture.verify()
    need(identity(source) == before, "terminal source identity changed")
    report_path = output / "projection-report.private.json"
    report_path.write_bytes(encoded(report))
    report_path.chmod(0o400)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "derivation", "delivery", "delivery-manifest", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--delivery-manifest-sha256", required=True)
    args = parser.parse_args()
    need(re.fullmatch("[0-9a-f]{64}", args.delivery_manifest_sha256), "explicit original delivery manifest SHA256 required")
    report = project(args.source, args.derivation, args.delivery, args.delivery_manifest,
                     args.delivery_manifest_sha256, args.output)
    print(json.dumps({key: report[key] for key in ("schema", "passed", "scope", "source", "files", "native_execution_performed", "qualification_transferred")}, sort_keys=True))


if __name__ == "__main__":
    main()
