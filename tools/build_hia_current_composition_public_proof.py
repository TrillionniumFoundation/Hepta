"""Build the explicit current public-proof successor from owned native inputs.

The old source assertions remain in their frozen observer. This successor names
the three actual changed modules and verifies complete scalar/call packing
against their unchanged HIA envelopes and role-table format. Two complete
current constructor/public-proof builds must agree. Prepared native compiler
and source-builder bytes may be reused without transferring qualification.
The 180/120/20/30-second component, call, flat and seed bounds remain unchanged.
"""
from __future__ import annotations

import argparse
import ast
from copy import deepcopy
import gzip
from hashlib import sha1, sha256
import io
import json
import os
import re
from pathlib import Path
import stat
import struct
import subprocess
import sys
import time
import traceback
from types import FunctionType
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/build_hia_current_composition_public_proof.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
SOURCE_BASE = "257f9665bbd2eb1db3ea2ad0680ced891455d351"
OWNED_PATHS = frozenset((SELF,))
RANK = "docs/HIA_NATIVE_NDU_RANK_BUILD.json"
CURRENT_RANK = {"bytes": 18102, "sha256": "a948698ecef6379fcfa7ca1c28a09057b2aab5a10586712980383e0c59d79966"}
SELFHOST = "examples/hia_bootstrap/selfhost.hepta"
AUTHORITY = {"bytes": 114992, "sha256": "0e59205db3c29c552a864f2bc171876eb2fe572facb01a803c74d2f594732924"}
ORIGINAL_PROOF_OBSERVER = "tools/build_hia_current_constructor_consumers.py"
ORIGINAL_PROOF_PIN = {"bytes": 17939, "sha256": "266232bd30ce52b5687e9d594d053aa8ecc1c41f1fd4314e80c01f3d0dc3b3aa"}
ROOT_ARCHIVE = {"bytes": 358303, "sha256": "bc530b57dd9ed9a9dc7e42c59381af570a1e8c79bcd5796f1390222d1cc6c95c"}
ROOT_CUSTODY = {"bytes": 7853, "sha256": "510122d24fd42c77a53f84e7b54f0f59b8eb75d7e935754ca4e2d61a8f50daf2"}
ROOT_ROWS = [
    {
        "name": "hia-seed-assembly",
        "bytes": 2253647,
        "sha256": "671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c",
        "git_blob": "d158dc426261df61635677f0a862cd93c7cf0fc6"
    },
    {
        "name": "hia-seed-projector",
        "bytes": 418284,
        "sha256": "bded06c364aa15811da6f3d005b31e06342df6261705db636692d73f41e37369",
        "git_blob": "bb7477ab9733433b89bcb825346544abdb82e0a0"
    },
    {
        "name": "hia-seed-backend",
        "bytes": 150975,
        "sha256": "d7d02d3dcd889c18e95645857df2b36871319ed11734df2ab4d9a8f42a1b66fb",
        "git_blob": "c48a3608c635c4e4054f6495df3e954cc4024844"
    },
    {
        "name": "hia-seed-filter-pack",
        "bytes": 14373,
        "sha256": "bd9f7c5d09a044737c549f860a581bb44e9d5e007fd9dd1ce15524cafff918f0",
        "git_blob": "f6a53305dc9ff5e92cd183f23d06155104973ee8"
    },
    {
        "name": "hia-cold-qualification-driver",
        "bytes": 334723,
        "sha256": "fdc5fc15f0f46e91553973fa5c55fc72e2f35630639a7674d894b404996b3b97",
        "git_blob": "4aa142ff27ad22c205aa3be6420543fe767972cd"
    },
    {
        "name": "hia-independent-subprocess",
        "bytes": 155730,
        "sha256": "85d1e1a6b05351a4bc35ec210b69fa86d32ea7f63dfb629c477d93af606ee99b",
        "git_blob": "c6628c3cb45c245c02cfe3d529142cfed7f2c71b"
    },
    {
        "name": "hia-cold-process-owner",
        "bytes": 171178,
        "sha256": "73760d10a5084b3cf4b87385ef3f9432c9f15fa96caab699134b484ca710bcb3",
        "git_blob": "07d5c2961e0a632056555a67c871adb161a9bb9f"
    }
]

def require(condition, message):
    if not condition:
        raise ValueError("current public-proof preparation: " + message)

def pin(raw):
    require(type(raw) is bytes, "complete immutable bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}

def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()

def _object(pairs):
    value = {}
    for name, item in pairs:
        require(name not in value, "duplicate input field")
        value[name] = item
    return value

def checked_root_receipt(path, take, expected_head):
    path = Path(path).resolve(strict=True)
    raw = take(path)
    value = json.loads(raw, object_pairs_hook=_object)
    require(canonical(value) == raw and type(value) is dict and set(value) == {
        "schema", "source_head", "archive", "custody", "bootstrap",
        "physical_identity_is_new", "historical_qualification_reused", "whole_cold_qualified"},
        "complete bootstrap input locator differs")
    require(value["schema"] == "hepta.audit.public-proof-bootstrap-inputs.v1"
            and value["source_head"] == expected_head
            and value["archive"] == ROOT_ARCHIVE and value["custody"] == ROOT_CUSTODY
            and value["physical_identity_is_new"] is True
            and value["historical_qualification_reused"] is False
            and value["whole_cold_qualified"] is False, "bootstrap scope or exact provenance differs")
    archive = take(path.parent / "bootstrap-originals.zip")
    custody = take(path.parent / "CUSTODY.json")
    require(pin(archive) == ROOT_ARCHIVE and pin(custody) == ROOT_CUSTODY,
            "complete original bootstrap archive or custody differs")
    rows = value["bootstrap"]
    require(type(rows) is list and len(rows) == len(ROOT_ROWS) == 7,
            "complete seven-root inventory required")
    with zipfile.ZipFile(io.BytesIO(archive)) as packed:
        require(len(packed.infolist()) == 7
                and set(packed.namelist()) == {row["name"] for row in ROOT_ROWS},
                "original root archive domain differs")
        for row, expected in zip(rows, ROOT_ROWS, strict=True):
            require(type(row) is dict and set(row) == {"name", "path", "bytes", "sha256"},
                    "one complete bootstrap locator required")
            target = path.parent / "roots" / expected["name"]
            require(row == {"name": expected["name"], "path": str(target),
                            "bytes": expected["bytes"], "sha256": expected["sha256"]},
                    "bootstrap names, paths or declared bytes differ")
            current = take(target)
            require(pin(current) == {"bytes": expected["bytes"], "sha256": expected["sha256"]}
                    and sha1(b"blob " + str(len(current)).encode() + b"\0" + current).hexdigest()
                        == expected["git_blob"]
                    and packed.read(expected["name"]) == current
                    and stat.S_IMODE(target.stat().st_mode) == 0o500,
                    "complete bootstrap bytes, mode or original member differ")
    return raw, rows

def checked_public_proof_body(read):
    original = read(ORIGINAL_PROOF_OBSERVER)
    current = read(SELF)
    require(pin(original) == ORIGINAL_PROOF_PIN and current == EXECUTED_SOURCE,
            "complete public-proof observer source differs")
    def selected(raw):
        module = ast.parse(raw)
        body = [node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == "build"]
        require(len(body) == 1, "one public-proof observer build entry required")
        functions = [node for node in body[0].body if isinstance(node, ast.FunctionDef)
                     and node.name == "build_proof"]
        require(len(functions) == 1, "one original complete public-proof body required")
        return functions[0], ast.get_source_segment(raw.decode(), functions[0])
    old_node, old_text = selected(original)
    new_node, new_text = selected(current)
    forward = old_text
    for before, after in PROOF_BODY_EDITS:
        require(forward.count(before) == 1 and after not in forward,
                "proof successor edit is not unique")
        forward = forward.replace(before, after, 1)
    require(forward == new_text, "proof successor has an unreviewed body change")
    restored = new_text
    for before, after in reversed(PROOF_BODY_EDITS):
        require(restored.count(after) == 1, "proof successor inverse is not unique")
        restored = restored.replace(after, before, 1)
    inverse_node = ast.parse(restored).body[0]
    require(restored == old_text
            and ast.dump(old_node, include_attributes=False) == ast.dump(inverse_node, include_attributes=False),
            "complete original proof body inverse differs")
    return {"observer": ORIGINAL_PROOF_PIN, "complete_original_function_bytes": pin(old_text.encode()),
            "complete_current_function_bytes": pin(new_text.encode()),
            "full_text_and_AST_inverse_verified": True, "whole_original_body_unchanged": False,
            "exact_edits": ["three observed current source/image identities",
                            "complete current scalar/call packing against the fixed native format"],
            "all_other_original_compares_roles_and_bounds_unchanged": True}


PROOF_PREVIOUS = {"bytes": 83673, "sha256": "4d3e017a8b920dea3f54d2c430cdb000d1d7fb6474fccf38c35d5c3627566730"}
CURRENT_PROOF_CHANGES = {
  "examples/hia_bootstrap/core_admission.hepta": {
    "source": {
      "bytes": 451157,
      "sha256": "f04bd06d91ec335044393f9ca0e15ca4a22d3034ebaa21dde4fcc087d71cfecc"
    },
    "image": {
      "bytes": 561951,
      "sha256": "388e89bdac8e1d9e97c234a096bb4ac45094eecce37a813759c18d0a44a3ce2e"
    },
    "previous_source": {
      "bytes": 448506,
      "sha256": "4b6ccb348425daa48438c761fd412ada38d9adb191ba75211a4ce0670e5bd3b8"
    },
    "previous_image": {
      "bytes": 561405,
      "sha256": "3e9bde68624660d0266cafe29fb5d62428afd64b2b282958d82545fa19d232c9"
    }
  },
  "examples/hia_bootstrap/json_canonical.hepta": {
    "source": {
      "bytes": 113760,
      "sha256": "a04967ccb25f17dc90c65b14acf7a9a5d4af812c15375404fe5fb761c271b092"
    },
    "image": {
      "bytes": 162894,
      "sha256": "6f81a53d2c57532a092433b247e0f5f77cb8d3635924e17f417f36da7b249152"
    },
    "previous_source": {
      "bytes": 111109,
      "sha256": "c224e05b5f57dae96cd7894438a5097f305a1420eccab035b6f4ee7824274064"
    },
    "previous_image": {
      "bytes": 162062,
      "sha256": "c094c139c627571180462cb4b4f529e9f75f3996cba2f0ac67ce1d18d412b935"
    }
  },
  "examples/hia_bootstrap/selfhost.hepta": {
    "source": {
      "bytes": 477114,
      "sha256": "07ee6df7b1ff1ede23ba23434d1324f0de29dec461b6a24ec7bafc530decf37f"
    },
    "image": {
      "bytes": 650214,
      "sha256": "66494bfb1bd0824bf956e25c387d1cd38950a1b26445de92b685f07293dfdb9a"
    },
    "previous_source": {
      "bytes": 475486,
      "sha256": "d128e3db025798e802847184a95f798b6d9923c5ca5deb601bb35e009e374a6b"
    },
    "previous_image": {
      "bytes": 646696,
      "sha256": "cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03"
    }
  }
}
PROOF_ENVELOPES = {
  "scalar": {
    "path": "examples/hia_bootstrap/native_scalar_proof_packer.hepta",
    "source": {
      "bytes": 26326,
      "sha256": "302ec8499851730a8213fe1beedcfc1f438cebb06f489c699c2460b7c063be89"
    },
    "prefix": {
      "bytes": 992,
      "sha256": "bab8dcf487c62364ca613197e55105118945d0c988f2f216eeb3a6764fbce7dd"
    },
    "hole": 739,
    "table": 848,
    "roles": 9,
    "body": {
      "bytes": 15319,
      "sha256": "3d2fa3a9f69c518ce71179d9abd1359ec35ad9948609253484ff4bb41bcfae50"
    }
  },
  "call": {
    "path": "examples/hia_bootstrap/native_call_proof_packer.hepta",
    "source": {
      "bytes": 26501,
      "sha256": "cd7c8978dfba93b259ec659d9ec69ea9476411ef43ef7dfe5d559c7acfc70676"
    },
    "prefix": {
      "bytes": 1008,
      "sha256": "bf90af9a85fcf3dc77f909943447fbf9f4ec10642a75e47abb622738c3694988"
    },
    "hole": 739,
    "table": 848,
    "roles": 10,
    "body": {
      "bytes": 15492,
      "sha256": "03da182928b0811f2a3e167fbd1c24b0e8abe658bedbfd25502f7203d7c60ad6"
    }
  }
}
PROOF_BODY_EDITS = [["            require(pin(inputs[alias]) == previous[\"source_files\"][path]\n                    and pin(images[alias]) == previous[\"images\"][path],\n                    \"unchanged proof component differs: \" + alias)","            expected_source, expected_image = current_proof_module(path, previous)\n            require(pin(inputs[alias]) == expected_source and pin(images[alias]) == expected_image,\n                    \"explicit current proof component differs: \" + alias)"],["        require(pin(scalar) == previous[\"products\"][proof.PUBLISHED[0]]\n                and pin(calls_image) == previous[\"products\"][proof.PUBLISHED[1]], \"unchanged current proof products differ\")","        require(scalar == reference_proof_product(\"scalar\", tuple(flat(name) for name in proof.SCALAR), source)\n                and calls_image == reference_proof_product(\"call\", tuple(flat(name) for name in proof.CALL), source),\n                \"complete current scalar/call native packing differs from the fixed role format\")"]]
PREPARED_SOURCE_HEAD = "543a768696b786795446be491652a0afc5970c44"
PREPARED_SOURCE_TREE = "024ff810fb265a476aa01d1e32d284ea3a3f0dd1"
PREPARED_ARTIFACT = {"id": 16834923561, "bytes": 39625260, "sha256": "4d3ddbd3e85cfc722d2797b1bd4d36bd9134577815e505d1441d54a6ad97049d"}
ORIGINAL_FAILED_ARTIFACT = {"id": 16833826891, "bytes": 32115734, "sha256": "8ed12ae120fdd8fbb21c7d71cab0c07c0f00004b632a1b273f95ed59712dfaef"}

def current_proof_module(path, previous):
    require(path in previous["source_files"] and path in previous["images"],
            "proof module is outside the original domain")
    if path not in CURRENT_PROOF_CHANGES:
        return previous["source_files"][path], previous["images"][path]
    row = CURRENT_PROOF_CHANGES[path]
    require(previous["source_files"][path] == row["previous_source"]
            and previous["images"][path] == row["previous_image"],
            "complete predecessor proof component differs")
    return row["source"], row["image"]

def checked_prepared_products(path, take, expected_head):
    raw = take(path)
    value = json.loads(raw, object_pairs_hook=_object)
    require(canonical(value) == raw and type(value) is dict and set(value) == {
        "schema", "source_head", "original_source_head", "original_source_tree",
        "original_run", "original_artifact", "readback_artifact", "native_inputs",
        "physical_identity_is_new", "historical_qualification_reused"},
        "complete prepared-input locator differs")
    require(value["schema"] == "hepta.audit.current-public-proof-prepared-inputs.v1"
            and value["source_head"] == expected_head
            and value["original_source_head"] == PREPARED_SOURCE_HEAD
            and value["original_source_tree"] == PREPARED_SOURCE_TREE
            and value["original_run"] == 49442364784
            and value["original_artifact"] == ORIGINAL_FAILED_ARTIFACT
            and value["readback_artifact"] == PREPARED_ARTIFACT
            and value["physical_identity_is_new"] is True
            and value["historical_qualification_reused"] is False,
            "original prepared-input provenance differs")
    require(set(value["native_inputs"]) == {"compiler", "source_builder"},
            "original prepared product role inventory differs")
    result = {}
    expected = {
        "compiler": {"bytes": 650214, "sha256": "66494bfb1bd0824bf956e25c387d1cd38950a1b26445de92b685f07293dfdb9a"},
        "source_builder": {"bytes": 823345, "sha256": "5e1228727bb9e72077defc5b2bf8fe818b5440361e7b3442372a19bc0fe7b624"},
    }
    for name, wanted in expected.items():
        row = value["native_inputs"][name]
        require(type(row) is dict and set(row) == {"path", "bytes", "sha256"}
                and {key: row[key] for key in ("bytes", "sha256")} == wanted,
                "original native input declaration differs")
        item = Path(row["path"])
        require(item.is_absolute() and not item.is_relative_to(ROOT),
                "native input must be explicit and outside source")
        result[name] = take(item)
        require(pin(result[name]) == wanted, "complete original native input bytes differ")
    return raw, result

def proof_envelope(raw, kind):
    """Read the complete fixed HIA envelope, without executing an author or assembler."""
    require(kind in ("scalar", "call"), "unknown fixed proof product")
    spec = PROOF_ENVELOPES[kind]
    require(pin(raw) == spec["source"], "complete fixed proof packer source differs")
    text = raw.decode("ascii")
    start = text.index("\nfn f4(") + 1
    end = text.index("\nfn ", start)
    body = text[start:end]
    require(pin(body.encode()) == spec["body"], "complete proof envelope function differs")
    lines = body.splitlines()
    require(lines[:2] == [
        "fn f4(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)",
        "block b0(v0:mutbuf)"]
        and lines[-2:] == ["  ret(v1)", "end"], "proof envelope control flow differs")
    constants, writes = {}, []
    for line in lines[2:-2]:
        item = re.fullmatch(r'  (v[0-9]+):u64 = const\(\) \{"value":([0-9]+)\}', line)
        if item is not None:
            name, number = item.group(1), int(item.group(2))
            require(name not in constants and 0 <= number <= 0xffffffffffffffff,
                    "proof envelope constant differs")
            constants[name] = number
            continue
        item = re.fullmatch(
            r'  (v[0-9]+):u64 = call\(v0,(v[0-9]+),(v[0-9]+),(v[0-9]+)\) \{"function":"f7"\}', line)
        require(item is not None, "unsupported fixed envelope instruction")
        name, at_name, value_name, size_name = item.groups()
        require(name not in constants
                and all(key in constants for key in (at_name, value_name, size_name)),
                "proof envelope SSA relation differs")
        at, value, size = (constants[key] for key in (at_name, value_name, size_name))
        require(0 <= at < 65536 and 1 <= size <= 8 and at + size <= spec["prefix"]["bytes"],
                "proof envelope literal extent differs")
        writes.append((at, value, size))
        constants[name] = 0
    require(constants.get("v1") == 0, "proof envelope return differs")
    prefix = bytearray(spec["prefix"]["bytes"])
    covered = bytearray(len(prefix))
    for at, value, size in writes:
        require(not any(covered[at:at + size]), "proof envelope writes overlap")
        prefix[at:at + size] = value.to_bytes(8, "little")[:size]
        covered[at:at + size] = bytes([1]) * size
    require(all(covered) and pin(bytes(prefix)) == spec["prefix"],
            "whole original proof envelope differs")
    hole, table, count = spec["hole"], spec["table"], spec["roles"]
    require(prefix[:6] == b"\x7fELF\x02\x01"
            and prefix[hole - 1:hole + 4] == b"\xe8\0\0\0\0"
            and prefix[table:table + 16 * count] == bytes(16 * count)
            and prefix[96:112] == bytes(16), "original proof template patch sites differ")
    return prefix

def reference_proof_product(kind, parts, read):
    """Compare every packed byte against the unchanged native role-table format."""
    spec = PROOF_ENVELOPES[kind]
    require(type(parts) is tuple and len(parts) == spec["roles"]
            and all(type(raw) is bytes and 0 < len(raw) <= 1048576 for raw in parts),
            "original scalar/call role count or extent differs")
    expected = proof_envelope(read(spec["path"]), kind)
    hole, table = spec["hole"], spec["table"]
    for index, raw in enumerate(parts):
        aligned = (len(expected) + 7) & ~7
        expected.extend(bytes(aligned - len(expected)))
        if index == 0:
            struct.pack_into("<i", expected, hole, aligned - hole - 4)
        struct.pack_into("<QQ", expected, table + 16 * index, aligned - table, len(raw))
        expected.extend(raw)
    require(len(expected) <= 8388608, "original scalar/call image bound exceeded")
    struct.pack_into("<QQ", expected, 96, len(expected), len(expected))
    return bytes(expected)


def git_read(root, *args):
    env = {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C",
           "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0"}
    return subprocess.check_output(["/usr/bin/git", "--no-replace-objects", "-C", str(root), *args],
                                   env=env, timeout=30)


def ordinary_read(path):
    path = Path(path)
    require(path.is_absolute() and all(not part.is_symlink() for part in (path, *path.parents)),
            "physical input contains a symlink: " + str(path))
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
            "ordinary unaliased physical input required: " + str(path))
    raw = path.read_bytes()
    after = path.lstat()
    stamp = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mode, s.st_nlink, s.st_mtime_ns, s.st_ctime_ns)
    require(stamp(before) == stamp(after), "physical input changed during capture: " + str(path))
    return raw, after


def source_snapshot(root, expected_head, *, reference_files=None, strict=True):
    """Read every original Git member, including after a failed construction."""
    root = Path(root)
    rows, errors = [], []
    if reference_files is None:
        members = []
        entries = git_read(root, "ls-tree", "-r", "-z", "--full-tree", expected_head).split(b"\0")
        for entry in entries:
            if entry:
                metadata, name = entry.split(b"\t", 1)
                mode, kind, expected = metadata.decode().split()
                members.append((name.decode(), mode, kind, expected))
    else:
        members = [(row["path"], row["expected_mode"], "blob", row["expected_git_blob"])
                   for row in reference_files]
    for name, mode, kind, expected in members:
        row = {"path": name, "expected_mode": mode, "expected_git_blob": expected}
        try:
            require(kind == "blob" and mode in ("100644", "100755"), "unsupported source member")
            raw, info = ordinary_read(root / name)
            actual = sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
            actual_mode = "100755" if stat.S_IMODE(info.st_mode) == 0o755 else (
                "100644" if stat.S_IMODE(info.st_mode) == 0o644 else oct(stat.S_IMODE(info.st_mode)))
            row.update(mode=actual_mode, git_blob=actual, **pin(raw))
            require(actual == expected and actual_mode == mode, "physical source differs from Git")
        except BaseException as error:
            row["error"] = type(error).__name__ + ": " + str(error)
            errors.append({"path": name, "error": row["error"]})
        rows.append(row)
    state = {}
    for key, command in (
        ("head", ("rev-parse", "HEAD")), ("tree", ("rev-parse", "HEAD^{tree}")),
        ("index", ("ls-files", "--stage", "-z")), ("status", ("status", "--porcelain=v1")),
        ("unknown", ("ls-files", "--others", "-z")),
    ):
        try:
            raw = git_read(root, *command)
            state[key] = pin(raw) if key == "index" else raw.decode().strip() if key in ("head", "tree") else raw.decode()
        except BaseException as error:
            state[key] = {"error": type(error).__name__ + ": " + str(error)}
            errors.append({"state": key, "error": state[key]["error"]})
    if state.get("head") != expected_head or state.get("status") != "" or state.get("unknown") != "":
        errors.append({"state": "closed_source", "error": "HEAD, index or unknown source inventory differs"})
    result = {"schema": "hepta.audit.current-ndu-source-snapshot.v1",
              "reference": expected_head, "files": rows, "state": state, "errors": errors,
              "all_original_members_attempted": True}
    if strict:
        require(not errors, "source snapshot failed: " + json.dumps(errors[:3], sort_keys=True))
    return result


def source_modification(before, after):
    """Separate a witnessed difference from an incomplete terminal observation."""
    if before is None or after is None:
        return None
    previous = {row["path"]: row for row in before["files"]}
    for row in after["files"]:
        old = previous.get(row["path"])
        if old is not None:
            for key in ("git_blob", "mode"):
                if type(old.get(key)) is str and type(row.get(key)) is str and old[key] != row[key]:
                    return True
    for key in ("head", "tree", "index", "unknown"):
        old = before["state"].get(key)
        current = after["state"].get(key)
        comparable = (type(old) is str and type(current) is str) if key != "index" else (
            type(old) is dict and type(current) is dict
            and set(old) == set(current) == {"bytes", "sha256"})
        if comparable and old != current:
            return True
    if before == after and not after["errors"]:
        return False
    return None


def finalize_capture(root, expected_head, before, captured, output, report,
                     original_error, loaded_sources, save):
    """Complete failure-path observations without replacing the original error."""
    errors = []

    def record(stage, error):
        errors.append({"stage": stage, "error": type(error).__name__ + ": " + str(error)})

    try:
        loaded_sources()
    except BaseException as error:
        record("loaded-source", error)
    after = None
    try:
        after = source_snapshot(root, expected_head,
                                reference_files=None if before is None else before["files"], strict=False)
        after_raw = canonical(after)
        report["source_after"] = {"files": len(after["files"]), "errors": len(after["errors"]), **pin(after_raw)}
        report["source_unchanged"] = before is not None and before == after and not after["errors"]
        if after["errors"] or not report["source_unchanged"]:
            record("source-comparison", ValueError("complete source/HEAD/index observation differs or no admitted baseline"))
        try:
            (Path(output) / "SOURCE_AFTER.json").write_bytes(after_raw)
        except BaseException as error:
            record("source-after-save", error)
    except BaseException as error:
        report["source_unchanged"] = False
        record("source-after", error)

    report["source_modified"] = source_modification(before, after)
    observations = []
    for path, expected in sorted(captured.items()):
        row = {"path": str(path), "before": pin(expected)}
        try:
            actual, _ = ordinary_read(path)
            row["after"] = pin(actual)
            require(actual == expected, "terminal captured bytes differ: " + str(path))
        except BaseException as error:
            row["error"] = type(error).__name__ + ": " + str(error)
            record("captured-input:" + str(path), error)
        observations.append(row)
    report["captured_inputs"] = {str(path): pin(raw) for path, raw in sorted(captured.items())}
    report["postflight"] = {
        "source_before_established": before is not None,
        "all_original_source_members_attempted": after is not None and after["all_original_members_attempted"],
        "all_captured_inputs_attempted": True,
        "captured_inputs": observations,
        "captured_inputs_unchanged": all("error" not in row for row in observations),
        "after_errors": errors,
        "original_error_preserved": original_error is not None,
    }
    report["passed"] = (original_error is None and report.get("construction_completed") is True
                        and not errors and report.get("source_unchanged") is True)
    try:
        save()
    except BaseException as error:
        report["passed"] = False
        record("final-evidence-save", error)
        if original_error is None:
            raise
        # A failed filesystem cannot carry its own new receipt. Keep the initial
        # exception and make this additional observation visible on the stream.
        try:
            print("NDU_POSTFLIGHT_SAVE_ERROR", type(error).__name__, str(error), file=sys.stderr, flush=True)
        except BaseException:
            pass
    if original_error is None:
        require(report["passed"], "complete terminal source/capture observation failed")


def build(source_root, root_receipt, output, expected_head, prepared_products=None):
    root = Path(source_root).resolve(strict=True)
    output = Path(output).absolute()
    require(root == ROOT and not output.is_relative_to(root), "selected executing source/output differs")
    require(type(expected_head) is str and len(expected_head) == 40
            and all(c in "0123456789abcdef" for c in expected_head), "exact source commit required")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    (output / "tmp").mkdir(mode=0o700)
    os.environ["TMPDIR"] = str(output / "tmp")
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    sys.dont_write_bytecode = True

    started = time.monotonic()
    phase, deadline = "admission", time.monotonic() + 180
    calls, captured = [], {}
    cas = output / "native-cas"
    cas.mkdir(mode=0o700)
    report = {
        "schema": "hepta.hia.current-composition-public-proof-development.v1",
        "scope": "DEVELOPMENT_CONSTRUCTION_ONLY", "passed": False,
        "source_head": expected_head, "whole_cold_qualified": False,
        "whole_native_release_qualified": False, "installed_release_qualified": False,
        "worker_qualified": False, "historical_qualification_reused": False,
        "original_call_seconds": 120, "original_component_seconds": 180,
        "original_flat_observation_seconds": 20, "original_seed_call_seconds": 30,
        "phases": [], "products": [],
    }
    before = None
    original_error = None

    def git(*args):
        return git_read(root, *args)

    def take(path):
        path = Path(path)
        raw, _ = ordinary_read(path)
        require(path not in captured or captured[path] == raw, "captured input changed: " + str(path))
        captured[path] = raw
        return raw

    def source(name):
        if not name.startswith(("examples/", "tools/", "docs/", "hepta/")):
            name = "examples/hia_bootstrap/" + name
        require(not Path(name).is_absolute() and ".." not in Path(name).parts, "invalid source member")
        return take(root / name)

    def loaded_sources():
        for name, module in tuple(sys.modules.items()):
            filename = getattr(module, "__file__", None)
            if not filename:
                continue
            path = Path(filename).resolve()
            selected = name == "__main__" or name.split(".", 1)[0] in ("tools", "hepta", "tests")
            if selected:
                require(path.is_relative_to(root) and path.suffix == ".py", "loaded source is outside selected root: " + name)
                take(path)

    def retain(raw):
        row = pin(raw)
        target = cas / (row["sha256"] + ".gz")
        if target.exists():
            require(gzip.decompress(target.read_bytes()) == raw, "CAS collision")
        else:
            with target.open("xb") as stream:
                stream.write(gzip.compress(raw, compresslevel=1, mtime=0))
        return row

    def save():
        report.update(seconds=time.monotonic() - started, native_calls=len(calls))
        (output / "report.json").write_bytes(canonical(report))
        (output / "native-calls.json").write_bytes(canonical(calls))

    def remaining():
        left = deadline - time.monotonic()
        require(left > 0, "original component deadline reached")
        return left

    def begin(name):
        nonlocal phase, deadline
        phase, deadline = name, time.monotonic() + 180
        print("BEGIN_CURRENT_PUBLIC_PROOF_PREPARATION", name, flush=True)

    def finish():
        left = remaining()
        report["phases"].append({"name": phase, "passed": True, "seconds": 180 - left,
                                 "original_limit_seconds": 180})
        save()

    def native(program, operation, wire):
        loaded_sources()
        row = {"ordinal": len(calls), "phase": phase, "operation": operation,
               "program": retain(program), "input": retain(wire), "status": "intent"}
        calls.append(row)
        save()
        start = time.monotonic()
        call_error = None
        try:
            result = source_build._run_captured(program, operation, wire, output, timeout=min(120, remaining()))
            row.update(status="returned", returncode=result.returncode,
                       stdout=retain(result.stdout), stderr=retain(result.stderr))
            require(result.returncode == 0 and result.stderr == b"" and result.stdout,
                    "native component call refused at ordinal " + str(row["ordinal"]))
            remaining()
        except BaseException as error:
            call_error = error
            row.update(status="exception", error=type(error).__name__ + ": " + str(error))
            for key in ("stdout", "stderr"):
                raw = getattr(error, key, None)
                if type(raw) is bytes:
                    try:
                        row[key] = retain(raw)
                    except BaseException as retention_error:
                        row[key + "_retention_error"] = type(retention_error).__name__ + ": " + str(retention_error)
            raise
        finally:
            row["seconds"] = time.monotonic() - start
            try:
                save()
            except BaseException as save_error:
                row["save_error"] = type(save_error).__name__ + ": " + str(save_error)
                if call_error is None:
                    raise
        return result

    def call(program, operation, wire):
        return native(program, operation, wire).stdout

    def new_builds(declaration=None):
        def capture_sources(named):
            return {alias: take(declaration) if name == RANK and declaration is not None
                    else source(name) for alias, name in named.items()}

        def compile_sources(named):
            raw = capture_sources(named)
            frame = call(seed, "sources", source_build._named_source_request(raw))
            return frame, source_build._compiled_sources(frame, raw), raw
        return NativeReleaseSources(seed, compile_sources, capture_sources, call)

    def compile_flat(directory, label, compiler_path, raw, fill=0):
        require(remaining() >= 20, "insufficient time for the original flat observation")
        loaded_sources()
        compiler_raw = take(compiler_path)
        path, receipt = qualification.compile_stage(directory, label, compiler_path, raw, workspace_fill=fill)
        image = take(path)
        source_build._check_compile_receipt(receipt, compiler=compiler_raw, source=raw, produced=image)
        remaining()
        report.setdefault("compile_receipts", []).append({"label": label, "receipt": receipt})
        save()
        return path, image

    def build_proof(builds, normalizer, destination):
        historical = json.loads(source(proof.RECEIPT))
        previous = json.loads(source("docs/HIA_PROOF_CONSTRUCTOR_SUCCESSOR.json"))["native_construction"]["report"]
        named = {Path(proof.proof_source_path(row["path"])).name: proof.proof_source_path(row["path"])
                 for row in historical["modules"]}
        require(len(named) == len(historical["modules"]), "proof source aliases are not unique")
        first, images, inputs = builds(named)
        second, repeated, repeated_inputs = builds(named)
        require(first == second and images == repeated and inputs == repeated_inputs,
                "two complete proof compilations differ")
        for row in historical["modules"]:
            path = proof.proof_source_path(row["path"])
            alias = Path(path).name
            expected_source, expected_image = current_proof_module(path, previous)
            require(pin(inputs[alias]) == expected_source and pin(images[alias]) == expected_image,
                    "explicit current proof component differs: " + alias)
        small, si, _ = builds.kit_objects(proof.FILTER_POLICY, "native_filter_packer.hepta")
        wide, wi, _ = builds.kit_objects(proof.FILTER_POLICY, proof.WIDE_FILTER)
        require(si["selfhost.hepta"] == wi["selfhost.hepta"] == compiler, "proof kit compiler differs")
        wrappers = {}
        for name, is_wide in (("cold_sha256_alias_packer", False), ("native_scalar_proof_packer", False),
                              ("native_call_proof_packer", False), ("public_proof_facade_packer", True)):
            image = images[name + ".hepta"]
            wire = b"HIANPF01" + struct.pack("<QQ", 2 if is_wide else 1, len(image)) + image
            executable = call(wide if is_wide else small, "build", wire)
            ceiling = 67108864 if is_wide else 8388608
            prefix, sites = filters.template(wire_bytes=ceiling, output_bytes=ceiling,
                                              workspace_bytes=16777216)
            require(len(sites) == 1 and prefix[96:112] == bytes(16), "closed proof filter template differs")
            expected = bytearray(prefix)
            struct.pack_into("<I", expected, sites[0], len(prefix) - sites[0] - 4)
            struct.pack_into("<QQ", expected, 96, len(executable), len(executable))
            require(bytes(expected) + image == executable, "complete native filter differs")
            require(pin(executable) == historical["wrappers"][name], "unchanged proof wrapper differs")
            wrappers[name] = executable

        def flat(name):
            return images[Path(proof.proof_source_path(proof.BOOT + name + ".hepta")).name]

        def packed(name, magic, parts):
            wire = magic + struct.pack("<" + "Q" * len(parts), *map(len, parts)) + b"".join(parts)
            first, second = call(wrappers[name], None, wire), call(wrappers[name], None, wire)
            require(first == second, "two native proof pack calls differ")
            return first
        combined = packed("cold_sha256_alias_packer", b"HIASHA01", (flat("cold_sha256_stream"), flat("cold_sha256_nonalias")))
        require(pin(combined) == historical["combined_sha"], "unchanged proof SHA differs")
        scalar = packed("native_scalar_proof_packer", b"HIAMVK02", tuple(flat(name) for name in proof.SCALAR))
        calls_image = packed("native_call_proof_packer", b"HIAMCK01", tuple(flat(name) for name in proof.CALL))
        require(scalar == reference_proof_product("scalar", tuple(flat(name) for name in proof.SCALAR), source)
                and calls_image == reference_proof_product("call", tuple(flat(name) for name in proof.CALL), source),
                "complete current scalar/call native packing differs from the fixed role format")
        parts = tuple(combined if name == "cold_sha256_combined" else flat(name) for name in proof.FACADE_PREFIX)
        parts += (normalizer, scalar, calls_image, flat("bounded_unroll_receipt"))
        require(len(parts) == 16, "original public proof role inventory differs")
        facade = packed("public_proof_facade_packer", b"HIAUFP01", parts)
        require(len(facade) <= 16777216, "original public proof image bound exceeded")
        products = dict(zip(proof.PUBLISHED[:3], (scalar, calls_image, facade), strict=True))
        products[proof.NORMALIZER] = normalizer
        destination.mkdir(mode=0o700)
        for name, raw in products.items():
            path = destination / name
            path.write_bytes(raw)
            path.chmod(0o500)
            require(take(path) == raw, "complete proof product readback differs")
        return products


    try:
        require(git("rev-parse", "HEAD").decode().strip() == expected_head, "source HEAD differs")
        report["source_tree"] = git("rev-parse", "HEAD^{tree}").decode().strip()
        changed = set(git("diff", "--name-only", "--no-renames", SOURCE_BASE, "HEAD", "--").decode().splitlines())
        require(changed == OWNED_PATHS, "source successor changes paths outside the single observer")
        report["source_base"] = SOURCE_BASE
        before = source_snapshot(root, expected_head)
        (output / "SOURCE_BEFORE.json").write_bytes(canonical(before))
        report["source_before"] = {"files": len(before["files"]), **pin(canonical(before))}
        from tools import hia_native_cold_preseed as preseed
        from tools import build_hia_source_build as source_build
        from tools import qualify_hia_selfhost as qualification
        from tools.build_hia_native_store_release import NativeReleaseSources
        from tools.build_hia_core_static import source_constructor
        from tools.build_hia_nominal_constructor import TRANSPORT_ROLES
        from tools import generate_hia_proof_native_release as proof
        from tools import generate_hia_native_filter as filters
        from tools.generate_hia_source_build import PACK_MAGIC, ROLE_NAMES
        authority_raw = source("docs/HIA_NATIVE_SOURCE_AUTHORITY.json")
        require(pin(authority_raw) == AUTHORITY and len(json.loads(authority_raw)["paths"]) == 1913,
                "complete current 1913-source authority differs")
        current_rank_raw = source(RANK)
        require(pin(current_rank_raw) == CURRENT_RANK, "complete current NDU contract differs")
        current_rank = json.loads(current_rank_raw)
        require(len(current_rank["source_files"]) == 89, "complete current NDU source domain differs")
        current_sources = {name: source(name) for name in current_rank["source_files"]}
        require(all(sha256(raw).hexdigest() == current_rank["source_files"][name]
                    for name, raw in current_sources.items()), "actual current NDU source differs")
        report["original_public_proof_body"] = checked_public_proof_body(source)
        require(pin(source("docs/HIA_PROOF_CONSTRUCTOR_SUCCESSOR.json")) == PROOF_PREVIOUS,
                "complete predecessor proof declaration differs")
        receipt_raw, initial_roots = checked_root_receipt(root_receipt, take, expected_head)
        require(tuple(row["name"] for row in initial_roots) == preseed.ROOT_NAMES,
                "original complete bootstrap role inventory differs")
        require(qualification.NATIVE_OBSERVER is None and qualification.NATIVE_LINKED_OBSERVER is None
                and qualification._RELEASE_FLAT_OBSERVER.get() is None,
                "unrequested global or context observer selection")
        report.update(current_rank_contract=CURRENT_RANK, source_domain=89,
                      root_receipt=pin(receipt_raw), bootstrap_custody=ROOT_CUSTODY,
                      root_bytes_reused_without_qualification=True)
        loaded_sources()
        if prepared_products is None:
            begin("independent-native-compiler")
            boot = preseed.Builder(root, output / "compiler-bootstrap", root_receipt)
            boot.record.update(purpose="INDEPENDENT_COMPILER_B0_ONLY", partial_construction=True,
                               complete_entry_tool_preseed_executed=False)
            boot.save()
            original_invoke = boot.invoke
    
            def limited_seed(label, executable, raw, arguments=(), timeout=30):
                require(type(timeout) in (int, float) and 0 < timeout <= 30, "seed call budget differs")
                loaded_sources()
                take(executable)
                body = original_invoke(label, executable, raw, arguments, timeout=min(timeout, remaining()))
                take(executable)
                remaining()
                return body
    
            boot.invoke = limited_seed
            require(boot.profile("selfhost") == "word", "current compiler seed profile differs")
            first = boot.flat("selfhost")
            b0 = boot.publish("B0.flat", first, executable=False, inventory=False)
            generations = []
            compiler_path = b0
            compiler = first
            for number, fill in ((1, 0), (2, 0x5a), (3, 0)):
                compiler_path, compiler = compile_flat(output, "B" + str(number), compiler_path,
                                                       current_sources[SELFHOST], fill)
                generations.append(pin(compiler))
            require(generations[0] == generations[1] == generations[2],
                    "three complete compiler generations differ")
            report["compiler_generations"] = generations
            require(pin(compiler) == current_rank["current_construction"]["compiler"],
                    "current independent compiler differs from complete NDU declaration")
            report["compiler"] = pin(compiler)
            report["independent_seed_invocations"] = len(boot.record["invocations"])
            report["independent_seed_report"] = pin((output / "compiler-bootstrap/report.json").read_bytes())
            finish()
    
            begin("native-source-builder")
            source_raw = {name: source(name) for name in source_build.SOURCES[:3]}
            images = {}
            for label, name in (("policy", source_build.SOURCES[0]), ("packer", source_build.SOURCES[2])):
                images[label] = compile_flat(output, "source-" + label, compiler_path, source_raw[name])
            policy, packer = images["policy"][1], images["packer"][1]
            frame = struct.pack("<4Q", PACK_MAGIC, len(policy), len(compiler), len(packer)) + policy + compiler + packer
            require(len(frame) <= qualification.CAPACITY and remaining() >= 20, "source pack admission or time bound")
            pack_receipt, packed = qualification.invoke(output, "source-bootstrap-pack", images["packer"][0], frame)
            seed = source_build._check_pack_output(pack_receipt, packed, artifact=packer, source=frame)
            remaining()
            require(call(seed, "compile", current_sources[SELFHOST]) == compiler, "source builder compiler differs")
            wire = source_build._source_bundle([source_raw[name] for name in source_build.SOURCES[:3]])
            selected_sources = dict(zip(ROLE_NAMES, (source_raw[name] for name in source_build.SOURCES[:3]), strict=True))
            selected_images = dict(zip(ROLE_NAMES, (policy, compiler, packer), strict=True))
            original_rebuild = source_build._rebuild_source_seed
            require(original_rebuild.__closure__ is None, "original source-builder function has a new closure")
    
            def bounded_rebuild_call(program, operation, raw, directory):
                require(Path(directory) == output, "source-builder owned output changed")
                return native(program, operation, raw)
    
            # Only the call dispatcher belongs to this component deadline.  The
            # original function code, two-generation checks and return data remain.
            selected = FunctionType(original_rebuild.__code__,
                                    dict(original_rebuild.__globals__, _run_captured=bounded_rebuild_call),
                                    original_rebuild.__name__, original_rebuild.__defaults__)
            selected.__kwdefaults__ = deepcopy(original_rebuild.__kwdefaults__)
            seed, kit, seed_generations = selected(seed, wire, selected_sources, selected_images, output)
            require(source_build._rebuild_source_seed is original_rebuild, "original source-builder function changed")
            seed_path = output / "hia-source-build"
            seed_path.write_bytes(seed)
            seed_path.chmod(0o500)
            take(seed_path)
            (output / "sourcekit.bin").write_bytes(kit)
            require(pin(seed) == current_rank["current_construction"]["source_builder"],
                    "current native source builder differs from complete NDU declaration")
            report.update(source_builder=pin(seed), source_builder_generations=seed_generations,
                          pack_receipt=pack_receipt, private_rebuild_body_unchanged=True)
            finish()
        else:
            prepared_raw, prepared = checked_prepared_products(prepared_products, take, expected_head)
            compiler, seed = prepared["compiler"], prepared["source_builder"]
            require(pin(compiler) == current_rank["current_construction"]["compiler"]
                    and pin(seed) == current_rank["current_construction"]["source_builder"],
                    "prepared native inputs differ from current declared construction")
            report.update(compiler=pin(compiler), source_builder=pin(seed),
                          prepared_inputs=pin(prepared_raw), prerequisite_native_phases_reexecuted=False,
                          original_preparation_source=PREPARED_SOURCE_HEAD,
                          original_preparation_run=49442364784,
                          original_preparation_result="FAILED_AFTER_TWO_PASSED_PREREQUISITE_PHASES",
                          prepared_bytes_reused_without_qualification=True)
            remaining()

        admitted = {name: sha256(source(name)).hexdigest() for name in TRANSPORT_ROLES}
        previous_products = None
        for ordinal in (1, 2):
            begin("current-constructor-and-public-proof-" + str(ordinal))
            builds = new_builds()
            require(call(seed, "compile", current_sources[SELFHOST]) == compiler,
                    "original current self-compiler comparison differs")
            normalizer = take(source_constructor(output / ("normalizer-" + str(ordinal)),
                                                 (seed, builds, call), admitted))
            require(pin(normalizer) == current_rank["current_construction"]["normalizer"],
                    "actual constructor differs from independently observed current NDU constructor")
            products = build_proof(builds, normalizer, output / ("public-proof-" + str(ordinal)))
            require(previous_products is None or products == previous_products,
                    "two complete independent public-proof constructions differ")
            previous_products = products
            report["products"].append({name: pin(raw) for name, raw in products.items()})
            finish()
        report.update(construction_completed=True, independent_constructions=2,
                      independent_normalizer_constructions=2, all_four_complete_products_equal=True,
                      original_public_proof_body_unchanged=False,
                      original_public_proof_body_inverse_verified=True,
                      all_other_original_proof_comparisons_retained=True,
                      explicit_current_proof_component_sources=sorted(CURRENT_PROOF_CHANGES),
                      complete_current_scalar_call_reference_packing=True,
                      NDU_consumer_suite_executed=False, complete_entry_tool_preseed_executed=False)
    except BaseException as error:
        original_error = error
        report.update(error=type(error).__name__ + ": " + str(error), traceback=traceback.format_exc())
        raise
    finally:
        finalize_capture(root, expected_head, before, captured, output, report,
                         original_error, loaded_sources, save)
    return report



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--root-receipt", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--prepared-products", type=Path)
    args = parser.parse_args()
    report = build(args.source_root, args.root_receipt, args.output, args.expected_head, args.prepared_products)
    print(json.dumps({key: report[key] for key in ("passed", "seconds", "native_calls", "source_head")}, sort_keys=True))

if __name__ == "__main__":
    main()
