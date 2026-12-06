"""Pinned complete Git source input for the default native CLI installation test.

The capture is external data. It grants no cold, wheel, installed or execution
qualification. All file reads reuse the original committed Source/Capture
implementation; no support-contract digest is extended or recomputed here.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import subprocess

from tools.export_hia_native_cold_bootstrap import (
    Capture, Source, git_identity, need, physical, pin, unique,
)

SCHEMA = "hepta.hia.cli-complete-committed-source-fixture.v1"
CAPTURE_ENV = "HEPTA_HIA_CLI_INSTALLED_SOURCE_CAPTURE"
CAPTURE_SHA256_ENV = "HEPTA_HIA_CLI_INSTALLED_SOURCE_CAPTURE_SHA256"


def clean_selected(root, head, tree):
    need(re.fullmatch("[0-9a-f]{40}", head or "") is not None
         and re.fullmatch("[0-9a-f]{40}", tree or "") is not None,
         "exact committed source identity is required")
    expected = {"head": head, "tree": tree, "tracked_status": ""}
    need(git_identity(root) == expected, "selected complete source is not clean")
    return expected


def complete_sources(root, head, capture):
    source = Source(root, head, capture)
    need(bool(source.tree), "complete Git source inventory is empty")
    rows = {}
    for name in sorted(source.tree):
        mode, kind, blob = source.tree[name]
        raw = source.read(name)
        observed = capture.rows[str(root / name)]
        need(kind == "blob" and mode in ("100644", "100755")
             and bool(observed["identity"][2] & 0o111) == (mode == "100755"),
             "committed source mode differs: " + name)
        rows[name] = {**pin(raw), "git_mode": mode, "git_blob": blob}
    return rows


def capture_committed_source(root, head, tree, output):
    root, output = physical(Path(root), directory=True), Path(output)
    physical(output.parent, directory=True)
    need(not output.is_relative_to(root), "fixture capture must be outside the source tree")
    before = clean_selected(root, head, tree)
    capture = Capture()
    files = complete_sources(root, head, capture)
    capture.verify()
    after = clean_selected(root, head, tree)
    report = {
        "schema": SCHEMA, "source_root": str(root),
        "source_before": before, "source_after": after,
        "tracked_count": len(files), "files": files,
        "complete_git_blob_and_descriptor_capture": True,
        "whole_cold_qualified": False, "native_installation_qualified": False,
    }
    raw = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
    descriptor = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                         0o400)
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    need(Capture().read(output, pin(raw), maximum=16777216) == raw,
         "published external complete source capture differs")
    return pin(raw)


class CommittedSourceFixture:
    def __init__(self, root, receipt, expected_sha256):
        self.root = physical(Path(root), directory=True)
        self.receipt = Path(receipt)
        need(not self.receipt.is_relative_to(self.root),
             "fixture receipt must be outside the source tree")
        need(re.fullmatch("[0-9a-f]{64}", expected_sha256 or "") is not None,
             "independently selected complete capture SHA256 is required")
        self.capture = Capture()
        raw = self.capture.read(self.receipt, maximum=16777216)
        need(sha256(raw).hexdigest() == expected_sha256,
             "external complete source capture SHA256 differs")
        self.report = unique(raw)
        value = self.report
        need(type(value) is dict and set(value) == {
            "schema", "source_root", "source_before", "source_after",
            "tracked_count", "files", "complete_git_blob_and_descriptor_capture",
            "whole_cold_qualified", "native_installation_qualified"},
            "complete source fixture schema differs")
        need(value["schema"] == SCHEMA and value["source_root"] == str(self.root)
             and value["source_before"] == value["source_after"]
             and value["complete_git_blob_and_descriptor_capture"] is True
             and value["whole_cold_qualified"] is False
             and value["native_installation_qualified"] is False,
             "complete source fixture scope or selected path differs")
        self.head = value["source_before"]["head"]
        self.tree = value["source_before"]["tree"]
        need(clean_selected(self.root, self.head, self.tree) == value["source_before"],
             "complete source fixture identity differs")
        actual = complete_sources(self.root, self.head, self.capture)
        need(type(value["tracked_count"]) is int and value["tracked_count"] == len(actual)
             and value["files"] == actual,
             "complete source fixture omitted or changed a committed member")
        self.files = actual
        self.receipt_pin = pin(raw)
        self.verify()

    @classmethod
    def from_environment(cls, root):
        return cls(root, os.environ[CAPTURE_ENV], os.environ[CAPTURE_SHA256_ENV])

    def verify(self):
        self.capture.verify()
        need(clean_selected(self.root, self.head, self.tree) == self.report["source_before"],
             "complete fixture source identity changed")
        return self.receipt_pin

    def clone(self, destination):
        """Create a separate complete Git input, without borrowing source objects."""
        destination = Path(destination)
        physical(destination.parent, directory=True)
        need(not destination.exists() and not destination.is_symlink(),
             "fixture checkout output already exists")
        self.verify()
        environment = {name: value for name, value in os.environ.items()
                       if not name.startswith(("GIT_", "PYTHON"))}
        environment.update(GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0",
                           GIT_OPTIONAL_LOCKS="0", GIT_CONFIG_NOSYSTEM="1",
                           GIT_CONFIG_GLOBAL="/dev/null")
        command = ["/usr/bin/git", "--no-replace-objects", "-c", "core.hooksPath=/dev/null"]
        subprocess.run([*command, "clone", "--no-local", "--no-hardlinks",
                        "--no-checkout", "--", str(self.root), str(destination)],
                       env=environment, check=True, capture_output=True, timeout=120)
        subprocess.run([*command, "-C", str(destination), "-c", "core.autocrlf=false",
                        "checkout", "--detach", self.head],
                       env=environment, check=True, capture_output=True, timeout=120)
        selected = Capture()
        need(complete_sources(destination, self.head, selected) == self.files,
             "independent fixture checkout differs from every captured committed byte")
        for name, row in self.files.items():
            (destination / name).chmod(0o500 if row["git_mode"] == "100755" else 0o400)
        need(clean_selected(destination, self.head, self.tree) == self.report["source_before"],
             "independent fixture checkout lost the selected Git identity")
        selected = Capture()
        need(complete_sources(destination, self.head, selected) == self.files,
             "private-mode fixture checkout changed committed content or executable modes")
        selected.verify()
        self.verify()
        return {"head": self.head, "tree": self.tree, "tracked_count": len(self.files),
                "complete_source_capture": self.receipt_pin,
                "copied_checkout": str(destination), "independent_git_objects": True}
