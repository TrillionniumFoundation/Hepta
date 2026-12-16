"""Fixed installed Agent contract; never a per-request or environment selection.

The release generator creates the profile record before packaging. Both the
record and exact catalogue are installation inputs. This module only reads that
closed choice and rejects changes within an existing process.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import threading

EXTENDED = "agent-extended-v1"
NATIVE_C703 = "native-c703-v1"
PROFILE_SCHEMA = "hepta.hia.agent.installed-contract-profile.v1"
PROFILE_RESOURCE = "docs/HIA_AGENT_NATIVE_CONTRACT_PROFILE.json"
CATALOG_RESOURCE = "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"
_CATALOGS = {
    EXTENDED: ("ecbaecaa9cf622ce7a0c3513a8da9861998176f55c9c45a6bb82b7ff9c22cf29", 330970),
    NATIVE_C703: ("5fa3f5dd168df0eb4c3017df5326d916da0983ccc70c9ad2f4d862bb9913ca68", 237692),
}
_LOCK = threading.Lock()
_CAPTURE = None


@dataclass(frozen=True)
class InstalledContract:
    profile: str
    profile_bytes: bytes
    catalog_bytes: bytes
    catalog_sha256: str


def _pairs(items):
    value = {}
    for key, item in items:
        if key in value:
            raise ValueError("duplicate installed Agent contract profile field")
        value[key] = item
    return value


def _bounded_bytes(path, maximum):
    # Ordinary package resources also work on the hosted non-POSIX lane.
    # The extra byte detects growth without allocating the complete file.
    with path.open("rb") as source:
        raw = source.read(maximum + 1)
    if len(raw) > maximum:
        raise ValueError("installed Agent contract resource exceeds its bound")
    return raw


def _profile_resource_path(name):
    # Keep the ordinary source-anchor/installed-package rule portable.
    # This is location resolution, not an independent directory-authenticity proof.
    root = Path(__file__).resolve().parent.parent
    resource_root = root if (root / "pyproject.toml").is_file() else root / "hepta" / "_data"
    return resource_root / name


def _check_executing_source(profile):
    if os.name != "posix":
        if profile == NATIVE_C703:
            raise ValueError("native-c703 contract requires its POSIX executing-source binding")
        # The existing non-POSIX hosted lane has resource/source capture, not
        # the native POSIX loaded-code proof. Do not claim that equivalence.
        return
    from .hia_loaded_source import loaded_source_identity
    loaded_source_identity(__name__, (
        "hia_agent_contract_profile.py", "hia_native_admission_io.py",
    ))


def installed_contract():
    """Return one captured installed choice; no caller can supply its profile."""
    global _CAPTURE
    profile_path = _profile_resource_path(PROFILE_RESOURCE)
    raw = _bounded_bytes(profile_path, 1024)
    value = json.loads(raw, object_pairs_hook=_pairs)
    if (type(value) is not dict or set(value) != {"schema", "profile", "catalog_sha256"}
            or value["schema"] != PROFILE_SCHEMA or type(value["profile"]) is not str
            or value["profile"] not in _CATALOGS
            or value["catalog_sha256"] != _CATALOGS[value["profile"]][0]):
        raise ValueError("unsupported installed Agent contract profile")
    _check_executing_source(value["profile"])
    canonical = (json.dumps(value, ensure_ascii=False, sort_keys=True,
                            separators=(",", ":")) + "\n").encode("utf-8")
    if raw != canonical:
        raise ValueError("installed Agent contract profile is not its canonical record")
    _, catalog_bytes = _CATALOGS[value["profile"]]
    data = _bounded_bytes(_profile_resource_path(CATALOG_RESOURCE), catalog_bytes)
    if (len(data) != catalog_bytes or sha256(data).hexdigest() != value["catalog_sha256"]
            or _bounded_bytes(profile_path, 1024) != raw):
        raise ValueError("installed Agent contract catalogue or profile changed")
    captured = InstalledContract(value["profile"], raw, data, value["catalog_sha256"])
    with _LOCK:
        if _CAPTURE is None:
            _CAPTURE = captured
        elif _CAPTURE != captured:
            raise ValueError("installed Agent contract changed; observe the original operation")
        return _CAPTURE


def installed_contract_profile():
    return installed_contract().profile


def require_contract_profile(profile):
    if profile not in _CATALOGS or installed_contract_profile() != profile:
        raise ValueError("selected owner is outside the installed Agent contract profile")


if os.name == "posix":
    from .hia_loaded_source import register_loaded_module as _register_loaded_source
    _register_loaded_source(__name__)
