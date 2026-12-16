"""Select newly observed synchronized-base NDU inputs for package authoring.

The retained package author and its defaults remain complete and unchanged.
Explicit selection admits the original observation, both declarations and all
89 actual sources before running its complete 99-input/eight-member body in a
private namespace. No cold, delivery, installation or Worker claim is inherited.
"""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
from types import FunctionType

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_base_ndu_profile.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = "current-base-ndu-v1"
RANK = "docs/HIA_NATIVE_NDU_RANK_BUILD.json"
AUTHORITY = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
OBSERVER = "tools/build_hia_current_base_ndu.py"
AUTHOR = "tools/generate_hia_ndu_package_members.py"
EVIDENCE = "docs/hia_current_base_ndu_evidence/"
PREVIOUS = "docs/hia_current_composition_ndu_evidence/predecessor-contract.json"
REPORT = EVIDENCE + "report.json.gz"
CALLS = EVIDENCE + "native-calls.json.gz"
PINS = {
    PREVIOUS: (18012, "e97cb10f04a6eaf8e715d19c7f36b57305fce187688957f25af1a6a0bbae3630"),
    RANK: (18102, "ec0d0208ee83169074751173aed2e81d90c75e8f279fd91293b8e452ede33d5a"),
    REPORT: (39891, "ace2d936882d1c3344ada73863158c3d1b3e54267b04838fc2fddd66053636d8"),
    CALLS: (20789, "b20578701f60b00015737be8939a5bcba7641b1d3a2aab1c6f476658d152ac3e"),
    AUTHORITY: (115076, "e7f397672b56dd9a0cd5db61bad16b79954520a19ea658db20f4fdf3e77c4a38"),
    OBSERVER: (34092, "5a8b6b787d19cc50639c2bf0490a0ab447f0cd9cf9367650ba508eb72904b113"),
    AUTHOR: (15180, "f3fdacc2b7bbcfc4370c1bc1429da2d98b6e8cc6752cffa21137d3a2217c607a"),
}
# Exact schema-first bytes emitted by synchronize_authorities for this 1913 set.
CURRENT_AUTHORITY_WRITER_PIN = (
    114992, "08f2fa3ea89c9e0cc62570c21c9a216d2a170a4f6493a380a1d26a55d7c16e2c")
# The explicitly selected current VM caller appends one unrelated bundle source.
# Its actual authority and both complete bundle byte strings are captured below;
# the predecessor projection is only a comparison buffer, never a physical read.
CURRENT_VM_AUTHORITY_PIN = (
    115076, "e7f397672b56dd9a0cd5db61bad16b79954520a19ea658db20f4fdf3e77c4a38")
CURRENT_VM_BUNDLE = "examples/hia_bootstrap/cold_reference_word_current/cold_bundle_recipe.hiadat"
CURRENT_VM_BUNDLE_PIN = (
    306784, "8257c65385c2ee2dea01ef96a87cb17ee7a843dd98c4b9efba0c7f0fc62da379")
PARENT_BUNDLE = "examples/hia_bootstrap/cold_bundle_recipe.hiadat"
PARENT_BUNDLE_PIN = (
    306016, "e7f244f3cd9800190d1e21f9dd48217b713547f169ce8c6ccf154d49b60eb085")
REPORT_EXPANDED = (219917, "135030c7e8ea9e98062bda1eb7f3d990720ada51d052eb0d0009b9efaf2c3e57")
CALLS_EXPANDED = (141790, "c8005831810e39d411f7005e91b49c870d4de8aafdd2a005eabae05171216721")
OBSERVED_HEAD = "47e6609d0df60ba7862f833e6908a290274ee57e"
OBSERVED_TREE = "281f06ed0551e0798d785901596a020c6d308e5c"
OBSERVED_SOURCE_MAP = "a02e5c04a6ec46260f5de8b6188f7ad54e1a5bbb49a60a8f69c79622c5b53a5d"
OBSERVED_SOURCE_FILES = 11348
OBSERVED_SOURCE_MAP_BYTES = 4290805
OBSERVED_CAPTURE_COUNT = 325
OBSERVED_SOURCE_BASE = "1c220c2be4a640d2861fea48610cb55d8998d1d3"
OBSERVED_ROOT_RECEIPT = (1919, "17911a1aed245c9f3409817046301aca805aa976126c84bd52d06902f1ded51c")
PHASES = (
    "independent-native-compiler", "native-source-builder", "current-discovery",
    "original-complete-construction-1", "original-complete-construction-2",
)
CALL_COUNTS = {"native-source-builder": 5, "current-discovery": 64,
               "original-complete-construction-1": 68, "original-complete-construction-2": 68}


def require(condition, message):
    if not condition:
        raise ValueError("current NDU package profile: " + message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable bytes required")
    return len(raw), sha256(raw).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def _object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate object field")
        result[key] = value
    return result


def _json(raw):
    value = json.loads(raw, object_pairs_hook=_object)
    require(canonical(value) == raw, "complete canonical JSON encoding differs")
    return value


def _stamp(value):
    return (value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
            value.st_size, value.st_mtime_ns, value.st_ctime_ns)


def _require_bound():
    """Unbound drafts cannot select an author or consume a previous observation."""
    def digest(value, length):
        return (type(value) is str and len(value) == length
                and all(character in "0123456789abcdef" for character in value))
    for name, value in tuple(PINS.items()) + (("expanded report", REPORT_EXPANDED),
                                            ("expanded calls", CALLS_EXPANDED)):
        require(type(value) is tuple and len(value) == 2 and type(value[0]) is int
                and 0 < value[0] <= 16 << 20 and digest(value[1], 64),
                "actual current-base observation is not bound: " + name)
    require(digest(OBSERVED_HEAD, 40) and digest(OBSERVED_TREE, 40)
            and digest(OBSERVED_SOURCE_BASE, 40) and digest(OBSERVED_SOURCE_MAP, 64),
            "actual current-base source identity is not bound")
    require(all(type(value) is int and value > 0 for value in
                (OBSERVED_SOURCE_FILES, OBSERVED_SOURCE_MAP_BYTES, OBSERVED_CAPTURE_COUNT)),
            "actual current-base source/capture counts are not bound")


class Capture:
    """Separate actual reads from the labelled historical declaration."""
    def __init__(self, root, read=None):
        self.root = Path(root).resolve(strict=True)
        self.read_callback = read
        self.files = {}
        self.stamps = {}

    def _read(self, name, *, callback=True):
        require(type(name) is str, "source name must be text")
        relative = Path(name)
        require(not relative.is_absolute() and ".." not in relative.parts
                and str(relative) == name, "noncanonical source input")
        path = self.root / relative
        require(all(not item.is_symlink() for item in (path, *path.parents)),
                "source input contains a symlink: " + name)
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            before = os.fstat(descriptor)
            require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                    and 0 <= before.st_size <= 16 << 20,
                    "source is not a bounded ordinary file: " + name)
            chunks, size = [], 0
            while size <= before.st_size:
                chunk = os.read(descriptor, min(65536, before.st_size + 1 - size))
                if not chunk:
                    break
                chunks.append(chunk)
                size += len(chunk)
            raw = b"".join(chunks)
            if callback and self.read_callback is not None:
                supplied = self.read_callback(name)
                require(type(supplied) is bytes and supplied == raw,
                        "callback differs from actual physical source: " + name)
            after, named = os.fstat(descriptor), path.lstat()
            require(_stamp(before) == _stamp(after) == _stamp(named)
                    and len(raw) == before.st_size, "source changed while read: " + name)
            return raw, _stamp(after)
        finally:
            os.close(descriptor)

    def read(self, name):
        raw, identity = self._read(name)
        if name in self.files:
            require(raw == self.files[name] and identity == self.stamps[name],
                    "source changed between reads: " + name)
        self.files[name], self.stamps[name] = raw, identity
        return raw

    def exact(self, name):
        raw = self.read(name)
        require(pin(raw) == PINS[name], "complete declared input differs: " + name)
        return raw

    def verify(self):
        errors = []
        # No callback runs after the final physical pass. A callback therefore
        # cannot hide a changed earlier file by supplying its retained bytes.
        for callback in (True, False):
            for name, original in self.files.items():
                try:
                    current, identity = self._read(name, callback=callback)
                    require(current == original and identity == self.stamps[name],
                            "source changed before return: " + name)
                except BaseException as error:
                    errors.append((name, callback, repr(error)))
        require(not errors, "complete source postflight differs: " + repr(errors))


def _captured_namespace(raw, path, name):
    """Run captured, fully pinned author source in a new private namespace."""
    namespace = {"__name__": name, "__file__": str(path), "__package__": "tools"}
    exec(compile(raw, str(path), "exec", dont_inherit=True), namespace)
    return namespace


def _actual_authority(captured):
    """Return the complete physically captured authority for a fixed source set."""
    raw = captured.exact(AUTHORITY)
    require(pin(raw) == CURRENT_VM_AUTHORITY_PIN,
            "complete declared authority serialization differs")
    value = json.loads(raw, object_pairs_hook=_object)
    require(set(value) == {"schema", "paths"}
            and value["schema"] == "hepta.hia.native-source-authority.v1"
            and len(value["paths"]) == 1914 and value["paths"] == sorted(set(value["paths"]))
            and value["paths"].count(CURRENT_VM_BUNDLE) == 1,
            "current VM authority extension differs")
    predecessor = (json.dumps(dict(value, paths=[name for name in value["paths"]
                                                if name != CURRENT_VM_BUNDLE]), indent=2) + "\n").encode()
    require(pin(predecessor) == CURRENT_AUTHORITY_WRITER_PIN,
            "complete current VM authority predecessor differs")
    require(pin(captured.read(CURRENT_VM_BUNDLE)) == CURRENT_VM_BUNDLE_PIN
            and pin(captured.read(PARENT_BUNDLE)) == PARENT_BUNDLE_PIN,
            "complete current VM bundle inputs differ")
    return raw


def checked_observation(captured):
    _require_bound()
    report_raw = gzip.decompress(captured.exact(REPORT))
    calls_raw = gzip.decompress(captured.exact(CALLS))
    require(pin(report_raw) == REPORT_EXPANDED and pin(calls_raw) == CALLS_EXPANDED,
            "complete expanded observation differs")
    report, calls = _json(report_raw), _json(calls_raw)
    require(report["schema"] == "hepta.hia.current-composition-ndu-development.v1"
            and report["scope"] == "DEVELOPMENT_CONSTRUCTION_ONLY"
            and report["source_head"] == OBSERVED_HEAD and report["source_tree"] == OBSERVED_TREE
            and report["source_base"] == OBSERVED_SOURCE_BASE
            and report["passed"] is True and report["construction_completed"] is True
            and report["source_unchanged"] is True and report["source_modified"] is False,
            "actual constructor source or result differs")
    require(all(report[name] is False for name in (
        "historical_qualification_reused", "whole_cold_qualified", "whole_native_release_qualified",
        "installed_release_qualified", "worker_qualified")), "observation claims broader qualification")
    require(report["source_before"] == {"bytes": OBSERVED_SOURCE_MAP_BYTES, "files": OBSERVED_SOURCE_FILES,
                                        "sha256": OBSERVED_SOURCE_MAP}
            and report["source_after"] == dict(report["source_before"], errors=0)
            and report["postflight"]["after_errors"] == []
            and all(report["postflight"][name] is True for name in (
                "all_captured_inputs_attempted", "all_original_source_members_attempted",
                "captured_inputs_unchanged", "source_before_established")),
            "actual final source and captured-input checks differ")
    require(len(report["captured_inputs"]) == len(report["postflight"]["captured_inputs"]) == OBSERVED_CAPTURE_COUNT
            and all(row["before"] == row["after"] == report["captured_inputs"][row["path"]]
                    for row in report["postflight"]["captured_inputs"]),
            "complete actual capture inventory differs")
    require(report["root_receipt"] == {"bytes": OBSERVED_ROOT_RECEIPT[0],
                                        "sha256": OBSERVED_ROOT_RECEIPT[1]},
            "actual seven-root receipt differs")
    require([row["name"] for row in report["phases"]] == list(PHASES)
            and all(row["passed"] is True and row["original_limit_seconds"] == 180
                    and 0 <= row["seconds"] < 180 for row in report["phases"])
            and report["original_call_seconds"] == 120
            and report["original_component_seconds"] == 180
            and report["original_flat_observation_seconds"] == 20
            and report["original_seed_call_seconds"] == 30,
            "original phase or call budgets differ")
    require(report["native_calls"] == len(calls) == 205
            and [row["ordinal"] for row in calls] == list(range(205))
            and dict(Counter(row["phase"] for row in calls)) == CALL_COUNTS
            and all(row["status"] == "returned" and row["returncode"] == 0
                    and 0 <= row["seconds"] < 120 and row["stderr"] == {
                        "bytes": 0, "sha256": sha256(b"").hexdigest()}
                    and row["stdout"]["bytes"] > 0 for row in calls),
            "complete actual native calls differ")
    require(report["independent_constructions"] == 2
            and report["independent_normalizer_constructions"] == 3
            and report["independent_seed_invocations"] == 11
            and report["all_eight_complete_products_equal"] is True
            and len(report["products"]) == 2 and report["products"][0] == report["products"][1]
            and len(report["products"][0]) == 8
            and all(report[name] is True for name in (
                "original_stage_ndu_evaluator_unchanged", "original_stage_ndu_rank_unchanged",
                "private_rebuild_body_unchanged")), "complete original construction differs")
    previous_raw, rank_raw = captured.exact(PREVIOUS), captured.exact(RANK)
    previous, rank = _json(previous_raw), _json(rank_raw)
    require(report["predecessor_contract"] == {"bytes": PINS[PREVIOUS][0], "sha256": PINS[PREVIOUS][1]}
            and report["successor_contract"] == {"bytes": PINS[RANK][0], "sha256": PINS[RANK][1]}
            and rank["predecessor_contract_sha256"] == PINS[PREVIOUS][1]
            and len(rank["source_files"]) == report["source_domain"] == 89
            and rank["rank_roles"] == previous["rank_roles"] == report["actual_rank_roles"]
            and len(rank["rank_roles"]) == 21,
            "complete rank declaration or role domain differs")
    sources = {name: captured.read(name) for name in rank["source_files"]}
    require(all(sha256(raw).hexdigest() == rank["source_files"][name]
                for name, raw in sources.items()), "an actual current NDU source differs")
    observer_raw = captured.exact(OBSERVER)
    observer = _captured_namespace(observer_raw, captured.root / OBSERVER,
                                   "tools._captured_current_base_ndu_observer")
    import struct
    records = b"".join(struct.pack("<8sQQ32sQ", b"HIANKI01", kind,
        rank["products"][role]["bytes"], bytes.fromhex(rank["products"][role]["sha256"]), 0)
        for kind, role in ((0, "normalizer"), (1, "proof"), (3, "threshold")))
    expected = observer["successor_contract"](previous_raw, sources, report["compiler"],
        report["source_builder"], report["discovered_products"], records, report["actual_rank_roles"])
    require(canonical(expected) == rank_raw and report["unchanged_source_count"] == 86
            and set(report["changed_sources"]) == set(observer["SOURCE_CHANGES"])
            and set(report["changed_complete_products"]) == {"normalizer", "proof", "context"},
            "complete retained-to-current declaration replay differs")
    from tools.hia_native_worker_source_authority import parse_native_source_authority
    authority_raw = _actual_authority(captured)
    paths = parse_native_source_authority(authority_raw)
    expected_paths = 1914
    require(len(paths) == expected_paths and RANK in paths and set(sources) <= set(paths)
            and all(not name.endswith(".py") for name in paths),
            "fixed current native source authority differs")
    return report, rank


def _author_view(captured):
    from tools import generate_hia_ndu_package_members as original
    from hepta import hia_loaded_source as loaded
    raw = captured.exact(AUTHOR)
    path = captured.root / AUTHOR
    require(Path(original.__file__).resolve(strict=True) == path,
            "original package author is outside selected source")
    private = _captured_namespace(raw, path, original.__name__)
    functions = {name: value for name, value in private.items()
                 if type(value) is FunctionType and value.__globals__ is private}
    constants = ("OUTPUT", "CONTRACTS", "CURRENT_PROFILE", "RANK_PROFILE_PINS", "MEMBERS",
                 "INPUT_MAGIC", "OUTPUT_MAGIC", "ZIP_MAGIC", "WORK_BYTES")
    expected_constants = {name: deepcopy(private[name]) for name in constants}

    def verify(*, read_source=True):
        if read_source:
            require(captured.read(AUTHOR) == raw, "complete original author changed")
        for name, expected in functions.items():
            value = getattr(original, name, None)
            require(type(value) is FunctionType and value.__globals__ is vars(original)
                    and loaded._code_shape(value.__code__) == loaded._code_shape(expected.__code__)
                    and value.__defaults__ == expected.__defaults__
                    and value.__kwdefaults__ == expected.__kwdefaults__
                    and value.__annotations__ == expected.__annotations__
                    and value.__closure__ is None,
                    "loaded original author body or defaults differ: " + name)
        require(all(type(getattr(original, name, None)) is type(expected)
                    and getattr(original, name) == expected for name, expected in expected_constants.items()),
                "loaded original package constants differ")

    verify()
    require(PROFILE not in private["RANK_PROFILE_PINS"], "new profile overlaps an original declaration")
    private["RANK_PROFILE_PINS"] = dict(private["RANK_PROFILE_PINS"], **{PROFILE: PINS[RANK][1]})
    return private, verify


class _Source:
    def __init__(self, name, read):
        self.name, self.read = name, read

    def read_bytes(self):
        return self.read(self.name)


class _Root:
    def __init__(self, read):
        self.read = read

    def __truediv__(self, name):
        return _Source(str(name), self.read)


def package_policy(*, profile, root=ROOT, read=None):
    require(type(profile) is str and profile == PROFILE, "unknown exact construction profile")
    _require_bound()
    captured = Capture(root, read)
    original_error = None
    verify_author = None
    try:
        require(captured.read(SELF) == EXECUTED_SOURCE, "executing selector differs from complete source")
        report, rank = checked_observation(captured)
        author, verify_author = _author_view(captured)
        selected = _Root(captured.read)
        rows = author["inventory"](selected, profile=PROFILE)
        require(len(rows) == 99 and sum(bool(row["destination"]) for row in rows) == 8,
                "original 99-input/eight-member inventory differs")
        products = report["products"][0]
        require(all({"bytes": row["bytes"], "sha256": row["sha256"]} == products[row["name"]]
                    for row in rows[:8]), "package products differ from both actual constructions")
        document = author["document"](selected, profile=PROFILE)
        raw = author["render_assembly"](document).encode("ascii")
        verify_author()
        return raw
    except BaseException as error:
        original_error = error
        raise
    finally:
        after_errors = []
        try:
            captured.verify()
        except BaseException as after_error:
            after_errors.append(("complete package source postflight", after_error))
        if verify_author is not None:
            try:
                # The complete physical pass above is final: do not call an
                # external read callback while checking the loaded author.
                verify_author(read_source=False)
            except BaseException as after_error:
                after_errors.append(("loaded original author postflight", after_error))
        if after_errors:
            primary = original_error if original_error is not None else after_errors[0][1]
            for label, after_error in after_errors:
                if after_error is not primary:
                    primary.add_note(label + " also failed: " + repr(after_error))
            if original_error is None:
                raise primary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", required=True, choices=(PROFILE,))
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    _require_bound()
    authority_capture = Capture(ROOT)
    actual_authority = _actual_authority(authority_capture)
    try:
        raw = package_policy(profile=args.profile)
    finally:
        authority_capture.verify()
    path = ROOT / "examples/hia_bootstrap/ndu_package_members.hepta"
    if args.check:
        require(path.read_bytes() == raw, "generated current package policy differs")
    else:
        path.write_bytes(raw)
    print(json.dumps({"profile": PROFILE, "path": str(path.relative_to(ROOT)),
        "bytes": len(raw), "sha256": sha256(raw).hexdigest(), "source_count": 89,
        "native_authority_paths": len(json.loads(actual_authority)["paths"]),
        "package_inputs": 99, "package_members": 8,
        "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
        "installed_release_qualified": False, "worker_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
