"""Bind both complete predecessor Page author suites to explicit profile views.

The current generated files are read back first. Historical methods execute
unchanged against only the documented output-domain or two-path projection.
These views qualify an authoring relationship, never an installed Worker.
"""
from __future__ import annotations

import copy
from hashlib import sha256
from importlib import import_module
import json
import os
from pathlib import Path
import struct
import unittest

from tools import generate_hia_artifact_page_manifest as page

ROOT = Path(__file__).resolve().parents[1]
SELF = "tests/hia_page_profile_composition_scope.py"
FIXTURES = {
    "retained-profile": ("tests/fixtures/hia_page_profiles/retained_profile.py.txt",
        "882f6139626f1c782a845239bb97d50377fe7c39b24606f05abc7ecdea05caca",
        "ArtifactPageNativeSourceProfileTests"),
    "native-composition": ("tests/fixtures/hia_page_profiles/native_composition.py.txt",
        "de3a48d67150b3395ae08a5afe81e701d99a2631d9f3bb71ee50d093a0d97cce",
        "NativePageCompositionTests"),
}
RETAINED_CURRENT = (
    (114762, "9414e5fc7c330afed7c61a90aa9a6fc1ea06caebefb51160e96171187b0b0ec8"),
    (2833, "b0c381edc047b3ce9b8eef66d429d74353247548bc898e37a1692147a2978382"),
    (1907, "e771712d8c3f70dcb9c1c38a70112b19f150bc8ab288ff851059d1dd3dd1b261"),
)
ORIGINAL_PROFILE = {
    "02": "15c0d8571076779138d99d7231c53bbe0825ccb53c35ee593a688a5bba1ec2e5",
    "03": "27ff5c8167f61ee3f8bfcafe61d723622109081f16daee0110239583e8405785",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns,
            info.st_ctime_ns, info.st_mode, info.st_uid, info.st_gid, info.st_nlink)


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def outputs(result):
    source, table, model = result
    return source, table, encoded(model)


def _nodes(raw):
    require(len(raw) >= 24 and raw[:8] == b"HIASTD01", "Worker profile header differs")
    count, published = struct.unpack_from("<2Q", raw, 8)
    require(count <= 8192 and published <= 4096, "Worker profile count differs")
    result, at = [], 24
    for _ in range(count):
        require(at + 32 <= len(raw), "Worker profile node is truncated")
        op, handle, argc, size = struct.unpack_from("<4Q", raw, at)
        at += 32
        require(argc <= 4096 and at + argc * 8 + size <= len(raw),
                "Worker profile payload differs")
        args = struct.unpack_from("<" + "Q" * argc, raw, at)
        at += argc * 8
        result.append((op, handle, args, raw[at:at + size]))
        at += size
    require(at == len(raw), "Worker profile has unconsumed bytes")
    return published, result


def _binary(published, nodes):
    return struct.pack("<8s2Q", b"HIASTD01", len(nodes), published) + b"".join(
        struct.pack("<4Q", op, handle, len(args), len(payload)) +
        struct.pack("<" + "Q" * len(args), *args) + payload
        for op, handle, args, payload in nodes)


def _capture_payload(raw, mappings):
    require(len(raw) >= 8, "Worker source capture header differs")
    count, = struct.unpack_from("<Q", raw)
    require(count <= 64, "Worker source capture count differs")
    at, rows, changed = 8, [], []
    for _ in range(count):
        require(at + 16 <= len(raw), "Worker source capture record is truncated")
        a, b = struct.unpack_from("<2Q", raw, at)
        at += 16
        require(at + a + b <= len(raw), "Worker source capture strings are truncated")
        alias, path = raw[at:at+a], raw[at+a:at+a+b]
        at += a + b
        for kind, value in (("alias", alias), ("path", path)):
            if value in mappings:
                changed.append((kind, value, mappings[value]))
        alias, path = mappings.get(alias, alias), mappings.get(path, path)
        rows.append(struct.pack("<2Q", len(alias), len(path)) + alias + path)
    require(at == len(raw), "Worker source capture has unconsumed bytes")
    return struct.pack("<Q", count) + b"".join(rows), changed


def predecessor_profile(raw, protocol):
    """Invert exactly the two source-path nodes, retaining native mode 4.

    Normalizing that one native-mode byte must then reproduce the original
    complete frozen profile hash. Any unrelated node or byte change refuses.
    """
    require(protocol in ORIGINAL_PROFILE, "unknown predecessor protocol")
    mappings = {
        page.CURRENT_SOURCE_PATH.encode(): page.SOURCE_PATH.encode(),
        page.CURRENT_TABLE_PATH.encode(): page.TABLE_PATH.encode(),
        Path(page.CURRENT_TABLE_PATH).name.encode(): Path(page.TABLE_PATH).name.encode(),
    }
    published, nodes = _nodes(raw)
    original = copy.deepcopy(nodes)
    affected, changes = [], []
    for index, (op, handle, args, payload) in enumerate(nodes):
        if op != 1:
            continue
        converted, observed = _capture_payload(payload, mappings)
        if observed:
            affected.append(index)
            changes.extend(observed)
            nodes[index] = (op, handle, args, converted)
    require(affected == [57, 72], "Page source path projection changed another node")
    require(len(changes) == 3 and {old for _, old, _ in changes} == set(mappings),
            "Page source path projection is incomplete or repeated")
    mode_nodes = [i for i, row in enumerate(nodes)
                  if row[0] == 12 and row[3][:8] == b"HIAPMF01"]
    require(mode_nodes == [74], "Page native frame is not unique")
    mode = nodes[74]
    require(mode[3] == struct.pack("<8s3Q", b"HIAPMF01", 4, 0, 3),
            "Page native mode or complete argument domain differs")
    view = _binary(published, nodes)
    nodes[74] = (*mode[:3], struct.pack("<8s3Q", b"HIAPMF01", 3, 0, 3))
    normalized = _binary(published, nodes)
    require(sha256(normalized).hexdigest() == ORIGINAL_PROFILE[protocol],
            "complete original Worker profile inverse differs")
    restored_published, restored = _nodes(view)
    for index in affected:
        restored[index] = original[index]
    require(_binary(restored_published, restored) == raw,
            "Page path projection does not restore every current byte")
    return view


class _PathView(os.PathLike):
    def __init__(self, scope, path):
        self.scope, self.path = scope, Path(path)

    def __fspath__(self):
        return str(self.path)

    def __str__(self):
        return str(self.path)

    def __truediv__(self, other):
        return _PathView(self.scope, self.path / other)

    def read_bytes(self):
        return self.scope.read(self.path)

    def read_text(self, encoding="utf-8", errors=None):
        return self.read_bytes().decode(encoding, errors or "strict")

    def __getattr__(self, name):
        return getattr(self.path, name)


class _NativeAuthorView:
    SOURCE_PATH = page.CURRENT_SOURCE_PATH
    TABLE_PATH = page.CURRENT_TABLE_PATH

    def __getattr__(self, name):
        return getattr(page, name)

    def render(self, native_source_authority=None):
        selected = page.CURRENT_PROFILE if native_source_authority is not None else page.LEGACY_PROFILE
        return page.render(native_source_authority, profile=selected)


class Prepared:
    def __init__(self, which, *, root=ROOT):
        require(which in FIXTURES, "unknown original Page author scope")
        self.which, self.root = which, Path(root).resolve(strict=True)
        self.captured, self.views = {}, {}
        self.historical, self.retired_profile = {}, None
        self.authority = self.root / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
        paths = [
            SELF, FIXTURES[which][0], "docs/HIA_NATIVE_SOURCE_AUTHORITY.json",
            "tools/generate_hia_artifact_page_manifest.py",
            "tools/hia_artifact_page_worker_recipe.py",
            "tools/generate_hia_worker_install_recipes.py",
            "tools/generate_hia_native_worker_sources.py",
            "tools/hia_worker_protocol_model.py",
            *page.profile_paths(page.LEGACY_PROFILE),
            *page.profile_paths(page.CURRENT_PROFILE),
            "examples/hia_bootstrap/worker_install_profile.hiastd",
            "examples/hia_bootstrap/worker_install_v2_profile.hiastd",
        ]
        # worker_model reads the ABI documents for every scheduling family.
        # Capture those exact selected documents and their declaring sources
        # before either unchanged predecessor suite can call that model.
        from hepta.hia_worker_scheduling_bundle import FAMILIES
        from hepta import hia_core_lowering_selection as core
        paths.extend((
            "tools/generate_hia_worker_manifest.py",
            "tools/hia_worker_protocols.py",
            "tools/hia_native_worker_source_authority.py",
            "tools/build_hia_worker_release.py",
            "tools/build_hia_json_preflight.py",
            "hepta/hia_worker_scheduling_bundle.py",
            "hepta/hia_native_helpers.py",
            "hepta/hia_agent_contract.py",
            "hepta/hia_native_continuation_selection.py",
            core.ABI_SOURCE_V2,
        ))
        for module, _ in FAMILIES.values():
            selected = import_module("hepta.hia_" + module + "_selection")
            source = "hepta/hia_" + module + "_selection.py"
            require(Path(selected.__file__).resolve(strict=True) == self.root / source,
                    "Page model selection is outside the captured source root")
            paths.extend((source, selected.ABI_SOURCE))
        # The hosted predecessor model observes only these Python file names.
        # Seal the complete directory enumeration as well as the files read.
        self.runtime_names = tuple(sorted(p.name for p in (self.root / "hepta").glob("*.py")))
        for name in sorted(set(paths)):
            path = self.root / name
            if name == "examples/hia_bootstrap/worker_install_v2_profile.hiastd" and not os.path.lexists(path):
                from tools.hia_page_retired_profile import RetiredProfile
                self.retired_profile = RetiredProfile(self.root)
                self.historical[path] = self.retired_profile.raw
                continue
            require(path.is_file() and not path.is_symlink(), "Page scope input is not regular: " + name)
            before = _identity(path.stat())
            raw = path.read_bytes()
            require(_identity(path.stat()) == before, "Page scope input changed during capture: " + name)
            self.captured[path] = (before, raw)
        fixture = self.captured[self.root / FIXTURES[which][0]][1]
        require(sha256(fixture).hexdigest() == FIXTURES[which][1],
                "complete original Page test source differs")
        legacy = outputs(page.render())
        current = outputs(page.render(self.authority, profile=page.CURRENT_PROFILE))
        for names, values in ((page.profile_paths(page.LEGACY_PROFILE), legacy),
                              (page.profile_paths(page.CURRENT_PROFILE), current)):
            for name, raw in zip(names, values, strict=True):
                require(self.captured[self.root / name][1] == raw,
                        "actual current Page author output differs: " + name)
        retained = outputs(page.render(profile=page.CURRENT_PROFILE))
        require(tuple((len(raw), sha256(raw).hexdigest()) for raw in retained) == RETAINED_CURRENT,
                "complete fixed predecessor current-profile outputs differ")
        old_records = page.recipes(profile=page.CURRENT_PROFILE)
        new_records = page.recipes(self.authority, profile=page.CURRENT_PROFILE)
        require([r.encode() for r in old_records[:4]] == [r.encode() for r in new_records[:4]],
                "a historical Page record changed")
        expected = copy.deepcopy(old_records[-1])
        extent = page.native_scheduler_size(self.authority)
        expected.validators[0] = (1, 0, extent, extent, b"")
        require(len(old_records) == len(new_records) == 5
                and expected.encode() == new_records[-1].encode(),
                "native Page differs outside the complete exact-extent guard")
        if which == "retained-profile":
            self.views.update((self.root / name, raw) for name, raw in zip(
                page.profile_paths(page.CURRENT_PROFILE), retained, strict=True))
        else:
            for protocol, name in (("02", "worker_install_v2_profile.hiastd"),
                                   ("03", "worker_install_profile.hiastd")):
                path = self.root / "examples/hia_bootstrap" / name
                raw = self.historical[path] if path in self.historical else self.captured[path][1]
                if protocol == "03" and self.retired_profile is not None:
                    require(raw == self.retired_profile.current_raw,
                            "current Page profile differs from captured source")
                    raw = self.retired_profile.previous_current
                self.views[path] = predecessor_profile(raw, protocol)
        self._sealed_views = tuple(sorted((str(p), raw) for p, raw in self.views.items()))
        self.fixture = fixture
        self.verify()

    def read(self, path):
        path = Path(path)
        require(path in self.captured or path in self.historical,
                "unbound original Page fixture path: " + str(path))
        self.verify()
        raw = self.historical[path] if path in self.historical else self.captured[path][1]
        return self.views.get(path, raw)

    def verify(self):
        if self.retired_profile is not None:
            self.retired_profile.verify()
            require(self.historical == {self.root / "examples/hia_bootstrap/worker_install_v2_profile.hiastd":
                                       self.retired_profile.raw}
                    and not set(self.historical).intersection(self.captured),
                    "historical Page profile data or physical domain changed")
        else:
            require(not self.historical, "undeclared historical Page profile data")
        require(tuple(sorted(p.name for p in (self.root / "hepta").glob("*.py"))) == self.runtime_names,
                "Page predecessor runtime path enumeration changed")
        require(tuple(sorted((str(p), raw) for p, raw in self.views.items())) == self._sealed_views,
                "original Page profile view changed")
        for path, (before, raw) in self.captured.items():
            require(_identity(path.stat()) == before and path.read_bytes() == raw,
                    "Page composition input changed: " + str(path))
        require(sha256(self.fixture).hexdigest() == FIXTURES[self.which][1],
                "original Page method source changed")

    def evidence(self):
        self.verify()
        return {
            "scope": "COMPLETE_ORIGINAL_PAGE_AUTHOR_METHODS_ON_BOUND_PROFILE_VIEWS",
            "native_business_or_installation_qualified": False,
            "fixture_sha256": FIXTURES[self.which][1],
            "captured_inputs": {p.relative_to(self.root).as_posix():
                {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
                for p, (_, raw) in sorted(self.captured.items())},
            "historical_inputs": {p.relative_to(self.root).as_posix():
                {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
                for p, raw in sorted(self.historical.items())},
            "retired_profile_relation": (self.retired_profile.observation()
                                         if self.retired_profile is not None else None),
            "view_paths": [p.relative_to(self.root).as_posix() for p in sorted(self.views)],
        }


def load_original(which, module_name):
    prepared = Prepared(which)
    path, _, class_name = FIXTURES[which]
    namespace = {"__name__": module_name, "__file__": str(ROOT / "tests" / Path(path).name)}
    exec(compile(prepared.fixture, str(ROOT / path), "exec"), namespace)
    namespace["ROOT"] = _PathView(prepared, ROOT)
    if which == "native-composition":
        namespace["page"] = _NativeAuthorView()
    historical_worker = None
    if which == "retained-profile":
        from tools.hia_page_retired_profile import RetainedWorkerAuthor
        historical_worker = RetainedWorkerAuthor(prepared.retired_profile)
        namespace["worker_model"] = historical_worker.worker_model
        namespace["install"] = historical_worker.install
    cls = namespace[class_name]
    require(cls.setUp is unittest.TestCase.setUp and cls.tearDown is unittest.TestCase.tearDown,
            "original Page per-method setup scope changed")
    def set_up(self):
        prepared.verify()
        if historical_worker is not None:
            historical_worker.verify()
    def tear_down(self):
        prepared.verify()
        if historical_worker is not None:
            historical_worker.verify()
    cls.setUp, cls.tearDown = set_up, tear_down
    cls.original_page_scope_evidence = prepared.evidence()
    if historical_worker is not None:
        cls.original_page_scope_evidence["retained_worker_functions"] = historical_worker.observation()
    return cls
