"""Explicit seven-member successor of the complete 1911-source service profile.

The old authority and every retained construction operation remain fixed.
Only this separately selected profile admits the seven declared native inputs.
"""
from __future__ import annotations

import json
from tools import hia_front_word_c2_service_profile as prior

PROFILE = "inline-read-guarded-word-c2-extended-v1"
AUTHORITY_PROFILE = "inline-read-guarded-word-c2-extended-1918"
AUTHORITY = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
ADDITIONS = (
    "examples/hia_bootstrap/core_typed_workspace.hepta",
    "examples/hia_bootstrap/core_typed_workspace_json.hepta",
    "examples/hia_bootstrap/core_typed_workspace_materializer.hepta",
    "examples/hia_bootstrap/core_typed_workspace_projector.hepta",
    "hepta/native/carrier_cell_dispatch.inc",
    "hepta/native/carrier_image_dispatch.inc",
    "tools/hia_core_unpack_transaction.S",
)
PRIOR_AUTHORITY_PIN = (115145, "1f30383fb4fe89048a101bad22135d5bee8a5aeec080f05ec9911e6c3a837c48")
AUTHORITY_PIN = (115537, "92aa9153cd57334e13e050947ac4861c24b93dbed6fbe0c8cf71d0d11d6ff048")
PRIOR_PROFILE_PIN = (5679, "5fe851e4d62c8821f4310f7c21edaa7a31ef4e9291108130c0f89acbb4780093")
PRIOR_CAPTURE_PIN = (2113, "88b4570c2fc28dadb95f59e1cd0d4746183a039cfc39a7c9fbbeebbf93d0fe52")
PRIOR_PREPARATION_PIN = (5338, "c5d69d9ad370fff3fdfc2c264ddbddd4c1048f8c69613768c43ad149e855dd1f")
require, pin = prior.require, prior.pin
retained_function = prior.retained_function
replace_constants = prior.replace_constants


def encoded(value):
    return (json.dumps(value, indent=2) + "\n").encode()


def inverse_authority(raw):
    """Recover every byte of the fixed 1911 predecessor."""
    require(type(raw) is bytes and pin(raw) == AUTHORITY_PIN,
            "unreviewed complete extended source authority")
    value = json.loads(raw)
    require(type(value) is dict and set(value) == {"schema", "paths"}
            and value["schema"] == "hepta.hia.native-source-authority.v1",
            "extended source authority shape differs")
    paths = value["paths"]
    require(type(paths) is list and len(paths) == 1918
            and all(type(path) is str for path in paths)
            and paths == sorted(set(paths))
            and all(paths.count(path) == 1 for path in ADDITIONS)
            and encoded(value) == raw, "extended source authority canonical domain differs")
    parent = encoded(dict(value, paths=[path for path in paths if path not in ADDITIONS]))
    require(pin(parent) == PRIOR_AUTHORITY_PIN and prior.compose_authority(parent) == parent,
            "complete 1911-source authority inverse differs")
    require(encoded(dict(json.loads(parent),
                         paths=sorted([*json.loads(parent)["paths"], *ADDITIONS]))) == raw,
            "complete extended authority forward replay differs")
    return parent


def compose_authority(raw):
    require(type(raw) is bytes, "complete immutable source authority required")
    if pin(raw) == AUTHORITY_PIN:
        inverse_authority(raw)
        return raw
    require(pin(raw) == PRIOR_AUTHORITY_PIN and prior.compose_authority(raw) == raw,
            "explicit complete 1911-source authority required")
    value = json.loads(raw)
    require(not set(ADDITIONS).intersection(value["paths"]),
            "extended sources already belong to predecessor")
    result = encoded(dict(value, paths=sorted([*value["paths"], *ADDITIONS])))
    require(inverse_authority(result) == raw, "extended source authority composition differs")
    return result


def generate(root=prior.prior.original.ROOT, entry=True):
    # Both retained function layers keep their complete physical-source pins,
    # original graph, phase plans, import bounds and native limits.
    return retained_function(prior, "generate", PRIOR_PROFILE_PIN,
                             {"compose_authority": compose_authority, "PROFILE": PROFILE})(root, entry=entry)
