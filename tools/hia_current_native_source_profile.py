"""Select the one-source current native authority without enlarging old profiles.

The background-rank error-status adapter is the sole added native source.
Removing it recovers the complete original 1911-source authority. Construction
uses the unchanged borrowed-u64 graph, seven stages, sixty qualification phases
and original limits. This source selection does not grant native qualification.
"""
from __future__ import annotations

import json
from pathlib import Path

from tools import hia_borrowed_u64_cold_profile as borrowed
from tools import hia_front_word_c2_service_profile as service

ROOT = Path(__file__).resolve().parents[1]
PROFILE = "current-package-rank-status-1912-v1"
AUTHORITY = service.AUTHORITY
ADAPTER = "examples/hia_bootstrap/background_rank_error_status_packer.hepta"
PRIOR_AUTHORITY_PIN = (115145, "1f30383fb4fe89048a101bad22135d5bee8a5aeec080f05ec9911e6c3a837c48")
AUTHORITY_PIN = (115217, "9c91ed2a76c82c997815ff449ad5e5a47f5cc1806ecff1e549027675b6d2809f")
BORROWED_PROFILE_PIN = (17233, "51a87b38247b76b2ce940a1fa481b68645107193e8ca7ed199fe5077dc7b3eba")
SERVICE_PROFILE_PIN = (5679, "5fe851e4d62c8821f4310f7c21edaa7a31ef4e9291108130c0f89acbb4780093")
require, pin, encoded = service.require, service.pin, service.encoded
EXECUTED_SOURCE = Path(__file__).read_bytes()


def inverse_authority(raw):
    """Recover every byte of the 1911-source authority from its exact successor."""
    require(type(raw) is bytes and pin(raw) == AUTHORITY_PIN,
            "unreviewed complete current native source authority")
    value = json.loads(raw)
    require(type(value) is dict and set(value) == {"schema", "paths"}
            and value["schema"] == "hepta.hia.native-source-authority.v1",
            "current native source authority shape differs")
    paths = value["paths"]
    require(type(paths) is list and len(paths) == 1912
            and all(type(path) is str for path in paths)
            and paths == sorted(set(paths)) and paths.count(ADAPTER) == 1
            and encoded(value) == raw,
            "current native source authority canonical domain differs")
    previous = encoded(dict(value, paths=[path for path in paths if path != ADAPTER]))
    require(pin(previous) == PRIOR_AUTHORITY_PIN
            and service.compose_authority(previous) == previous,
            "complete 1911-source authority inverse differs")
    parent = json.loads(previous)
    require(encoded(dict(parent, paths=sorted([*parent["paths"], ADAPTER]))) == raw,
            "complete current native authority forward replay differs")
    return previous


def compose_authority(raw):
    """Admit only the independently named current authority and its exact parent."""
    require(type(raw) is bytes, "complete immutable native source authority required")
    if pin(raw) == AUTHORITY_PIN:
        inverse_authority(raw)
        return raw
    require(pin(raw) == PRIOR_AUTHORITY_PIN
            and service.compose_authority(raw) == raw,
            "explicit complete 1911-source authority required")
    value = json.loads(raw)
    require(ADAPTER not in value["paths"], "status adapter already belongs to predecessor")
    result = encoded(dict(value, paths=sorted([*value["paths"], ADAPTER])))
    require(inverse_authority(result) == raw,
            "current native authority composition differs")
    return result


def construction_function():
    """Retain the complete construction body in a private successor scope."""
    require(pin(Path(borrowed.__file__).read_bytes()) == BORROWED_PROFILE_PIN,
            "complete borrowed-u64 construction selection differs")
    require(pin(Path(service.__file__).read_bytes()) == SERVICE_PROFILE_PIN,
            "complete service construction selection differs")
    return service.retained_function(
        service.prior, "generate", service.PRIOR_PROFILE_PIN,
        {"compose_authority": compose_authority,
         "PROFILE": borrowed.PROFILE, "graph": borrowed.graph})


def generate(root=ROOT, entry=True):
    # The original function still verifies complete authors, physical phase
    # plans, current compiler, stage count, source coverage and import bounds.
    return construction_function()(root, entry=entry)
