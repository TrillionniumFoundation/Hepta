"""Author the complete current-to-integrated behavior source relation.

Both endpoints and every retained authority come from their exact public Git
objects.  Authoring records a source relation; it runs no behavior or product.
"""
from __future__ import annotations

import argparse
import ast
from difflib import SequenceMatcher
import gzip
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools import hia_behavior_current_service_successor as current


def _git(*args):
    return subprocess.check_output(
        ["git", "--no-replace-objects", "-C", str(ROOT), *args],
        env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
             "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0"}, timeout=30)


def _committed(name):
    raw = _git("show", current.SERVICE_SOURCE_BASE + ":" + name)
    current.require(raw == (ROOT / name).read_bytes(),
                    "retained behavior source differs from its public base: " + name)
    return raw


def _relation(before, after, path=current.SERVICE):
    old, new = before.splitlines(keepends=True), after.splitlines(keepends=True)
    old_offsets, new_offsets = [0], [0]
    for line in old:
        old_offsets.append(old_offsets[-1] + len(line))
    for line in new:
        new_offsets.append(new_offsets[-1] + len(line))
    edits = []
    for tag, i, j, a, b in SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if tag != "equal":
            edits.append({"old_offset": old_offsets[i], "new_offset": new_offsets[a],
                          "old_hex": b"".join(old[i:j]).hex(),
                          "new_hex": b"".join(new[a:b]).hex()})
    relation = {"path": path, "before": current.pin(before),
                "after": current.pin(after), "edits": edits}
    current.require(current.engine.project(after, relation, reverse=True) == before
                    and current.engine.project(before, relation, reverse=False) == after,
                    "authored complete behavior inverse or replay differs")
    return relation


def _ids(module, raw):
    tree = ast.parse(raw, filename=module)
    identifiers = []
    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        if not any(isinstance(base, ast.Attribute) and isinstance(base.value, ast.Name)
                   and base.value.id == "unittest" and base.attr == "TestCase"
                   for base in node.bases):
            continue
        names = sorted(item.name for item in node.body
                       if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
                       and item.name.startswith("test"))
        identifiers.extend(module + "." + node.name + "." + name for name in names)
    current.require(identifiers and len(identifiers) == len(set(identifiers)),
                    "original control module is empty or has duplicate method identities")
    return identifiers


def _tree(base):
    rows = {}
    for row in _git("ls-tree", "-r", "-z", base).split(b"\0"):
        if not row:
            continue
        metadata, name = row.split(b"\t")
        mode, kind, blob = metadata.decode().split()
        if kind == "blob":
            rows[name.decode()] = {"mode": mode, "blob": blob}
    return rows


def _blobs(rows, names):
    names = sorted(names)
    request = ("\n".join(rows[name]["blob"] for name in names) + "\n").encode()
    packed = subprocess.check_output(
        ["git", "--no-replace-objects", "-C", str(ROOT), "cat-file", "--batch"],
        input=request, env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                            "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0"}, timeout=30)
    result, cursor = {}, 0
    for name in names:
        end = packed.index(b"\n", cursor)
        blob, kind, extent = packed[cursor:end].decode().split()
        extent = int(extent)
        raw = packed[end + 1:end + 1 + extent]
        current.require(kind == "blob" and blob == rows[name]["blob"]
                        and len(raw) == extent and packed[end + 1 + extent:end + 2 + extent] == b"\n"
                        and current.identity(raw)["git_blob"] == blob,
                        "complete historical source Git object differs: " + name)
        result[name], cursor = raw, end + 2 + extent
    current.require(cursor == len(packed), "historical source batch has trailing objects")
    return result


def _registered_source(public):
    """Permit exactly the reviewed source-package additions, without code edits."""
    tree = ast.parse(public)
    selected = [node for node in tree.body if isinstance(node, ast.Assign)
                and any(isinstance(name, ast.Name) and name.id == "SOURCE_FILES"
                        for name in node.targets)]
    current.require(len(selected) == 1, "public package inventory binding differs")
    node = selected[0]
    current.require(isinstance(node.value, ast.Tuple), "public package inventory is not a tuple")
    names = {item.value for item in ast.walk(tree)
             if isinstance(item, ast.Constant) and type(item.value) is str}
    current.require(not set(names).intersection(current.CURRENT_REVIEW_SUPPORT),
                    "reviewed source package additions already overlap the public inventory")
    lines = public.decode().splitlines(keepends=True)
    current.require(lines[node.end_lineno - 1].strip() == ")",
                    "public package tuple has another complete source layout")
    lines[node.end_lineno - 1:node.end_lineno - 1] = [
        "    " + repr(name) + ",\n" for name in current.CURRENT_REVIEW_SUPPORT]
    return "".join(lines).encode()


def _cohort():
    current.require(_git("rev-parse", current.COHORT_HEAD + "^{tree}").decode().strip()
                    == current.COHORT_TREE, "public historical cohort tree differs")
    fixed = json.loads(_committed(current.carrier.BEHAVIOR_FIXTURE))
    names = set(fixed["stage_files"]) - set(fixed["entries"])
    historical, public = _tree(current.COHORT_HEAD), _tree(current.SERVICE_SOURCE_BASE)
    available = names.intersection(historical)
    before = _blobs(historical, available)
    baseline = _blobs(public, available)
    relations, endpoints = {}, {}
    registration = None
    for name in sorted(available):
        raw = (ROOT / name).read_bytes()
        if name == "tools/hia_selfhost_contract.py":
            current.require(raw == _registered_source(baseline[name]),
                            "current package source contains an unreviewed implementation change")
            registration = {"path": name, "public_base": current.pin(baseline[name]),
                            "physical_current": current.pin(raw),
                            "additions": list(current.CURRENT_REVIEW_SUPPORT)}
        else:
            current.require(raw == baseline[name],
                            "current historical-comparison input differs from its public base: " + name)
        if raw != before[name]:
            current.require(name not in current.AUTHORITIES,
                            "historical comparison would replace an original executing authority")
            relations[name] = _relation(before[name], raw, name)
            endpoints[name] = {"current": current.identity(raw), "cohort": current.identity(before[name])}
    current.require(len(relations) == current.COHORT_COUNT and registration is not None,
                    "historical cohort changed its exact complete nonentry inventory")
    value = {"schema": "hepta.hia.behavior-current-cohort-byte-relations.v1",
             "cohort_head": current.COHORT_HEAD, "cohort_tree": current.COHORT_TREE,
             "current_service_source_base": current.SERVICE_SOURCE_BASE, "relations": relations}
    decoded = current.canonical(value)
    current.require(len(decoded) <= 16 * 1024 * 1024, "historical relation archive exceeds its decoded bound")
    buffer = io.BytesIO()
    with gzip.GzipFile(filename="", fileobj=buffer, mode="wb", mtime=0) as stream:
        stream.write(decoded)
    archive = buffer.getvalue()
    current.require(len(archive) <= 2 * 1024 * 1024, "historical relation archive exceeds its physical bound")
    archive_identity = {"path": current.ARCHIVE, **current.pin(archive),
                        "decoded_bytes": len(decoded), "decoded_sha256": current.pin(decoded)["sha256"]}
    return archive, archive_identity, endpoints, sorted(names - set(historical)), registration


def build():
    tree = _git("rev-parse", current.SERVICE_SOURCE_BASE + "^{tree}").decode().strip()
    current.require(tree == current.SERVICE_SOURCE_TREE, "public behavior service tree differs")
    actual = _committed(current.SERVICE)
    prior = _git("cat-file", "blob", current.integrated.CURRENT["git_blob"])
    current.require(current.identity(actual) == current.CURRENT
                    and current.identity(prior) == current.integrated.CURRENT,
                    "complete behavior service endpoints differ from their Git objects")
    support = {name: _committed(name) for name in current.RETAINED_SUPPORT}
    authorities = {name: current.pin(_committed(name)) for name in current.AUTHORITIES}
    domains = {}
    for domain, modules in current.CONTROL_MODULES.items():
        domains[domain] = {
            "modules": list(modules),
            "ids": [identifier for module in modules
                    for identifier in _ids(module, support[module.replace(".", "/") + ".py"])],
        }
    archive, archive_identity, cohort_sources, unavailable, registration = _cohort()
    value = {
        "schema": current.SCHEMA, "scope": current.SCOPE,
        "service_source_base": current.SERVICE_SOURCE_BASE,
        "service_source_tree": current.SERVICE_SOURCE_TREE,
        "service": current.SERVICE, "current": current.CURRENT,
        "integrated_comparison": current.integrated.CURRENT,
        "service_relation": _relation(prior, actual),
        "authorities": authorities,
        "retained_support": {name: current.pin(raw) for name, raw in support.items()},
        "extra_support": list(current.EXTRA_SUPPORT),
        "control_domains": domains,
        "retained_stage_files": 472, "retained_entries": 12,
        "retained_physical_source_count": 502,
        "qualification": dict(current.QUALIFICATION),
        "cohort_head": current.COHORT_HEAD, "cohort_tree": current.COHORT_TREE,
        "cohort_sources": cohort_sources, "cohort_unavailable_sources": unavailable,
        "cohort_archive": archive_identity, "current_package_registration": registration,
    }
    return current.canonical(value), archive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    raw, archive = build()
    path = ROOT / current.SELF
    source = path.read_bytes()
    updated, count = re.subn(rb"^PROFILE_PIN = (?:None|\{[^\n]*\})$",
                             b"PROFILE_PIN = " + repr(current.pin(raw)).encode(),
                             source, flags=re.M)
    current.require(count == 1, "current behavior reader has no unique profile binding")
    if args.write:
        (ROOT / current.ARCHIVE).write_bytes(archive)
        (ROOT / current.PROFILE).write_bytes(raw)
        path.write_bytes(updated)
    else:
        current.require((ROOT / current.PROFILE).read_bytes() == raw and updated == source
                        and (ROOT / current.ARCHIVE).read_bytes() == archive,
                        "current behavior source relation requires exact regeneration")
    print(json.dumps({"profile": current.PROFILE, **current.pin(raw),
                      "cohort_sources": current.COHORT_COUNT, "archive": current.pin(archive),
                      "source_relation_only": True, "qualification_granted": False}, sort_keys=True))


if __name__ == "__main__":
    main()
