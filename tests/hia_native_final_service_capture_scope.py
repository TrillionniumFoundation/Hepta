"""Retain complete service capture tests over explicit historical fixture data.

The physical 1878-source authority is walked through the existing complete
inverse/forward relations. Old readers, pins, expected counts and test methods
are unchanged. Only the two named fixture bindings of the old service module
are selected, and their complete AST inverse is checked before discovery.
"""
import ast
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

from tools import hia_native_final_source_profile as final
from tools import hia_native_retirement_source_profile as retirement
from tools import hia_public_typed_source_profile as public
from tools import hia_typed_current_source_profile as typed
from tools import hia_current_native_source_profile as current
from tools import hia_front_word_c2_service_profile as service
from tests import hia_service_source_retained_scope as retained

ROOT = Path(__file__).resolve().parents[1]
SCOPE_PIN = (9621, "06cb72137a5216ec59eec78d510074e99beb4fea823fcaf1f77d32f657c67d8b")
MODULE = "tests/test_hia_service_source_capture.py"
MODULE_PIN = (4416, "1519062499c2016844eefe66a4748ae5c785c57348e8078b8a699b86dfdc15ba")
CLASSES = ("RetainedCommonManifestTests", "RetainedFrontendSourceCaptureTests",
           "CombinedFrontendWordC2SourceCaptureTests", "ServiceSourceCaptureTests")
PROFILE_PINS = {
    "tools/hia_native_final_source_profile.py": (16473, "d3c5d9fdc5e8c5da995384590fa14a6d96ed0cf2c42c52523d9743f9d2cca196"),
    "tools/hia_native_retirement_source_profile.py": (15692, "6ea29caea5e8a193dda25724e5d1d83a9e8f76db7aec025d0376f438fb677516"),
    "tools/hia_public_typed_source_profile.py": (11268, "4b4081d0fc20532d3b017c865efa0dc16ff0cc0e03b8dbb8360d06cd27c8adcd"),
    "tools/hia_typed_current_source_profile.py": (6370, "ecb57fa01c3020ffe6b0539a7189e1bff6786aba5007ea4a0b16ef01fb9af0c8"),
    "tools/hia_current_native_source_profile.py": (4201, "8de6b8edd0069c3baba2111df85c3fdbf266b4824f9fa743ff0794dd67548425"),
}


def authority_versions(raw=None):
    """Return whole authentic data at every existing authority boundary."""
    for name, expected in PROFILE_PINS.items():
        service.require(service.pin((ROOT / name).read_bytes()) == expected,
                        "complete authority projection reader differs: " + name)
    raw = (ROOT / final.AUTHORITY).read_bytes() if raw is None else raw
    values = [(final.PROFILE, raw)]
    for reader, name in ((final, retirement.PROFILE), (retirement, public.PROFILE),
                         (public, typed.PROFILE), (typed, current.PROFILE),
                         (current, service.AUTHORITY_PROFILE)):
        raw = reader.inverse_authority(raw)
        values.append((name, raw))
    service.require(service.compose_authority(raw) == raw,
                    "complete retained service authority differs")
    return tuple(values)


def service_authority(raw=None):
    return authority_versions(raw)[-1][1]


def capture_prior_scope(kind, *, workflow_inverse=None):
    """Supply historical fixture bytes to the unchanged complete C2 scope."""
    service.require(kind in ("common", "front_capture") and workflow_inverse is None,
                    "only retained capture fixture scopes are selected")
    bindings = dict(vars(service.prior))
    bindings.update(
        complete_common_authority=lambda raw: service.prior.complete_common_authority(
            service.inverse_authority(service_authority(raw))),
        inverse_authority=lambda raw: service.prior.inverse_authority(
            service.inverse_authority(service_authority(raw))))
    selected = service.retained_function(
        retained.retained, "scope", retained.RETAINED_SCOPE_PIN,
        {"current": SimpleNamespace(**bindings)})
    return selected(kind)


def retained_capture(kind):
    service.require(kind == "capture", "complete retained capture module required")

    def predecessor_read(name):
        service.require(name == service.AUTHORITY,
                        "only the named capture authority fixture is projected")
        return service.inverse_authority(service_authority())

    selected = service.retained_function(retained, "scope", SCOPE_PIN,
        {"prior_scope": capture_prior_scope, "predecessor_read": predecessor_read})
    return selected(kind)


def scope():
    """Discover all original classes without executing any of their tests."""
    raw = (ROOT / MODULE).read_bytes()
    service.require(service.pin(raw) == MODULE_PIN,
                    "complete original service capture test module differs")
    original = ast.parse(raw)
    selected = deepcopy(original)
    dump = lambda node: ast.dump(node, include_attributes=False)
    changes = (
        ("from tests.hia_service_source_retained_scope import scope", "scope = _retained_service_scope"),
        ("self.raw = (ROOT / current.AUTHORITY).read_bytes()", "self.raw = _service_authority()"),
    )

    def replace(tree, before, after):
        matches = []
        for owner in ast.walk(tree):
            for _, values in ast.iter_fields(owner):
                if isinstance(values, list):
                    matches.extend((values, index) for index, node in enumerate(values)
                                   if isinstance(node, ast.AST) and dump(node) == dump(before))
        service.require(len(matches) == 1, "one named service fixture binding required")
        values, index = matches[0]
        values[index] = deepcopy(after)

    parsed = [(ast.parse(before).body[0], ast.parse(after).body[0]) for before, after in changes]
    for before, after in parsed:
        replace(selected, before, after)
    restored = deepcopy(selected)
    for before, after in reversed(parsed):
        replace(restored, after, before)
    service.require(dump(restored) == dump(original),
                    "whole retained service capture AST inverse differs")
    namespace = {"__name__": "tests._native_final_retained_service_capture",
                 "__file__": str(ROOT / MODULE), "__package__": "tests",
                 "_retained_service_scope": retained_capture,
                 "_service_authority": service_authority}
    exec(compile(ast.fix_missing_locations(selected), str(ROOT / MODULE), "exec"), namespace)
    service.require(all(name in namespace for name in CLASSES),
                    "complete retained service capture class inventory differs")
    return namespace
