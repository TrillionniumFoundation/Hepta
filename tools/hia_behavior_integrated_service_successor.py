"""Read the integrated service through the fixed original behavior domain.

The actual 502-file capture is never replaced by reconstructed bytes.  This
reader retains the new complete source, checks two reversible service relations
and supplies only the named discovery comparison to the unchanged v7 reader.
It does not transfer historical behavior or native execution qualification.
"""
from __future__ import annotations

import json
from pathlib import Path
from types import MappingProxyType

from tools import hia_audit_package_successor as engine
from tools import hia_behavior_typed_service_successor as retained

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_behavior_integrated_service_successor.py"
PROFILE = "tests/fixtures/hia_behavior_integrated_service_successor_v1.json"
PROFILE_PIN = {"bytes": 164007, "sha256": "50a19e4d8b45907b66565f80b38845fba2cda83c24884ebc4382ca1a103c7a81"}
SCHEMA = "hepta.hia.behavior-integrated-service-input-successor.v1"
SCOPE = "EXPLICIT_INTEGRATED_SERVICE_TO_RETAINED_TYPED_AND_DISCOVERY_INPUTS"
SERVICE = retained.SERVICE
CARRIER = retained.CARRIER
CURRENT = {"bytes": 330634, "sha256": "c04126ec136c2b5f7d2f1e9234ba65f2f5065aa0965d652d0d73b00e750ecaf9",
           "git_blob": "4b5b5794f72ff2ea51ec3e558fcc4a9fc6f1f5d2"}
EXTRA_SUPPORT = (SELF, PROFILE, retained.SELF, retained.PROFILE,
                 retained.TYPED_PROFILE, retained.ENGINE)
REPORT_KEY = "integrated_service_input_successor"
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()
require, pin, identity, canonical = retained.require, retained.pin, retained.identity, retained.canonical


class Selection:
    """Keep physical custody distinct from both explicit historical inputs."""

    def __init__(self, root, take, captures, *, support_root=ROOT):
        from tools import hia_bootstrap_carrier_predecessor as carrier

        self.root, self.take = Path(root).resolve(strict=True), take
        self._captures = captures
        self.support = retained._SupportCapture(support_root)
        require(self.support.root / SELF == _EXECUTED_PATH
                and self.support.read(SELF) == _EXECUTED_SOURCE,
                "integrated service reader differs from its executing source")
        raw = self.support.read(PROFILE)
        require(pin(raw) == PROFILE_PIN, "integrated service relation fixture differs")
        selected = json.loads(raw, object_pairs_hook=retained._pairs)
        require(canonical(selected) == raw and set(selected) == {
            "schema", "scope", "source_base", "service", "current", "typed_predecessor",
            "service_relation", "carrier_relation", "retained_carrier", "retained_support",
            "extra_support", "retained_physical_source_count", "retained_stage_files",
            "retained_entries", "qualification_granted"}
            and selected["schema"] == SCHEMA and selected["scope"] == SCOPE
            and selected["source_base"] == "ad80d119f23ee2b2397df896daadff71a930fe84"
            and selected["service"] == SERVICE and selected["current"] == CURRENT
            and selected["typed_predecessor"] == retained.CURRENT
            and selected["extra_support"] == list(EXTRA_SUPPORT)
            and selected["retained_physical_source_count"] == 502
            and selected["retained_stage_files"] == 472 and selected["retained_entries"] == 12
            and selected["qualification_granted"] is False,
            "integrated service changed its explicit source comparison domain")
        require(set(selected["retained_support"]) == set(EXTRA_SUPPORT[2:]),
                "integrated service omitted retained comparison support")
        for name in EXTRA_SUPPORT[2:]:
            require(pin(self.support.read(name)) == selected["retained_support"][name],
                    "integrated service retained support differs: " + name)
        require(self.support.rows[retained.SELF][0] == retained._EXECUTED_SOURCE
                and Path(retained.__file__).resolve() == self.support.root / retained.SELF
                and self.support.rows[retained.ENGINE][0] == engine.EXECUTED_SOURCE
                and Path(engine.__file__).resolve() == self.support.root / retained.ENGINE,
                "integrated service is not using its captured comparison readers")
        require(type(captures) is dict and SERVICE in captures and CARRIER in captures
                and not set(EXTRA_SUPPORT).intersection(captures),
                "integrated service physical and support inventories overlap")
        fixed = captures[carrier.BEHAVIOR_FIXTURE][0]
        require(identity(fixed) == carrier.BEHAVIOR_FIXTURE_PIN,
                "integrated service fixed behavior fixture differs")
        fixture = json.loads(fixed, object_pairs_hook=retained._pairs)
        expected = set(fixture["stage_files"]) | set(carrier.RELATED_INPUTS) | {
            carrier.SELF, carrier.FIXTURE, carrier.BASE_READER,
            carrier.BEHAVIOR_READER, carrier.BEHAVIOR_FIXTURE}
        require(len(fixture["stage_files"]) == len(set(fixture["stage_files"])) == 472
                and len(fixture["entries"]) == 12 and set(captures) == expected
                and len(captures) == 502,
                "integrated service changed the complete retained capture domain")
        self._initial_capture = dict(captures)
        carrier._verify_current(self.root, take, captures, self._initial_capture)
        self._carrier_source = captures[CARRIER][0]
        require(self._carrier_source == carrier._EXECUTED_SOURCE
                and Path(carrier.__file__).read_bytes() == self._carrier_source,
                "integrated service carrier differs from its executing source")
        relation = selected["carrier_relation"]
        require(relation["path"] == CARRIER, "integrated service carrier path differs")
        carrier_prior = engine.project(self._carrier_source, relation, reverse=True)
        require(identity(carrier_prior) == selected["retained_carrier"]
                and engine.project(carrier_prior, relation, reverse=False) == self._carrier_source,
                "integrated service carrier inverse or forward replay differs")
        old_profile = json.loads(self.support.rows[retained.PROFILE][0], object_pairs_hook=retained._pairs)
        retained.carrier_predecessor(carrier_prior, old_profile, engine)
        self.actual = captures[SERVICE][0]
        self._service_row, self._service_identity = retained._physical(self.root, SERVICE)
        require(self._service_row == captures[SERVICE] and identity(self.actual) == CURRENT
                and carrier._read(self.root, SERVICE, take, captures) == self.actual,
                "integrated service differs from its complete physical capture")
        relation = selected["service_relation"]
        require(relation["path"] == SERVICE, "integrated service relation path differs")
        self.typed_comparison = engine.project(self.actual, relation, reverse=True)
        require(identity(self.typed_comparison) == retained.CURRENT
                and engine.project(self.typed_comparison, relation, reverse=False) == self.actual,
                "integrated service complete typed inverse or forward replay differs")
        typed = json.loads(self.support.rows[retained.TYPED_PROFILE][0], object_pairs_hook=retained._pairs)
        relation = typed["source_relations"][SERVICE]
        require(relation["path"] == SERVICE and relation["after"] == pin(self.typed_comparison)
                and relation["before"] == {key: retained.COMPARISON[key] for key in ("bytes", "sha256")},
                "integrated service selected another retained typed relation")
        self.comparison = engine.project(self.typed_comparison, relation, reverse=True)
        require(identity(self.comparison) == retained.COMPARISON
                and engine.project(self.comparison, relation, reverse=False) == self.typed_comparison,
                "integrated service complete discovery inverse or forward replay differs")
        self.extra_sources = MappingProxyType(dict(self.support.rows))
        self._support_root = self.support.root
        self._support_rows = self.support.rows
        self._support_identity_map = self.support.identities
        self._support_identities = dict(self.support.identities)
        self.report = {
            "schema": SCHEMA, "scope": SCOPE, "retained_scope": carrier.SCOPE,
            "profile": {"path": PROFILE, **PROFILE_PIN}, "service": SERVICE,
            "physical_current": CURRENT, "typed_comparison": retained.CURRENT,
            "comparison_source": retained.COMPARISON, "comparison_is_physical_source": False,
            "carrier_current": identity(self._carrier_source),
            "carrier_predecessor": selected["retained_carrier"],
            "complete_inverse_verified": True, "complete_forward_replay_verified": True,
            "retained_stage_files": 472, "retained_entries": 12,
            "retained_physical_source_count": len(captures),
            "extra_support_root": str(self.support.root),
            "extra_support_source_count": len(self.extra_sources),
            "extra_support_sources": {name: {**identity(value), "mode": mode}
                                      for name, (value, mode) in self.extra_sources.items()},
            "total_observed_source_count": len(captures) + len(self.extra_sources),
            "physical_capture_rewritten": False, "original_assertions_rewritten": False,
            "historical_qualification_transferred": False, "qualification": dict(retained.QUALIFICATION),
        }
        self._report = canonical(self.report)
        self._comparison, self._typed_comparison, self._current = self.comparison, self.typed_comparison, self.actual
        self._bound_history = None
        self.verify()

    def verify(self):
        from tools import hia_bootstrap_carrier_predecessor as carrier

        require(self.actual == self._current and self.comparison == self._comparison
                and self.typed_comparison == self._typed_comparison
                and canonical(self.report) == self._report
                and dict(self.extra_sources) == self.support.rows
                and set(self.support.rows) == set(EXTRA_SUPPORT)
                and self.support.root == self._support_root
                and self.support.rows is self._support_rows
                and self.support.identities is self._support_identity_map
                and self.support.identities == self._support_identities
                and self._captures == self._initial_capture,
                "integrated service comparison or physical support changed")
        require(retained._physical(self.root, SERVICE) == (self._service_row, self._service_identity)
                and self._captures[SERVICE] == self._service_row
                and self._captures[CARRIER][0] == self._carrier_source
                and Path(carrier.__file__).read_bytes() == self._carrier_source
                and carrier._EXECUTED_SOURCE == self._carrier_source,
                "integrated service source or carrier changed at terminal readback")
        self.support.verify()

    def bind(self, history):
        require(self._bound_history is None, "integrated service selection is already bound")
        self._bound_history = history
        history._integrated_service_input = self
        verify_history(history)


def verify_history(history):
    from tools import hia_bootstrap_carrier_predecessor as carrier

    selected = getattr(history, "_integrated_service_input", None)
    require(type(history) is carrier._History and type(selected) is Selection
            and selected._bound_history is history and selected.root == history._root
            and selected.take is history._take and selected._captures is history["captures"]
            and history["preparation"].get(REPORT_KEY) == selected.report,
            "integrated service selection lost its physical capture or comparison domain")
    selected.verify()
