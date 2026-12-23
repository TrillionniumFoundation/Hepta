"""Pure validation of a retained primitive Core admission observation.

The owning producer must check its live selection before calling this function.
Matching retained data grants neither native execution nor physical custody.
This module has no repository namespace, source checkout, image, or process
side effects and can be shared by repository and installed producers.
"""
from __future__ import annotations

import json
import re

OBSERVATION_SCHEMA = "hepta.hia.module-v9-native-core-observation.v1"


def _canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def _same_json(left, right):
    try:
        return type(left) is type(right) and _canonical(left) == _canonical(right)
    except (TypeError, ValueError, RecursionError):
        return False


def matches_core_observation(observation, program, binding):
    """Match only the existing finite observation contract and exact subject."""
    return (type(observation) is dict and set(observation) == {"schema", "observation_scope", "invocation",
        "canonical_core_sha256", "canonical_bytes", "native_entry_completed", "return_status",
        "owner_binding", "hosted_declaration_or_body_policy_used", "receipt_authorizes_execution"}
        and observation["schema"] == OBSERVATION_SCHEMA
        and type(observation["observation_scope"]) is str
        and re.fullmatch(r"[0-9a-f]{32}", observation["observation_scope"]) is not None
        and type(observation["invocation"]) is int and 1 <= observation["invocation"] <= 0xffffffffffffffff
        and observation["canonical_core_sha256"] == program.sha256
        and type(observation["canonical_bytes"]) is int and observation["canonical_bytes"] == len(program.canonical_bytes)
        and observation["native_entry_completed"] is True
        and type(observation["return_status"]) is int and observation["return_status"] == 0
        and _same_json(observation["owner_binding"], binding)
        and observation["hosted_declaration_or_body_policy_used"] is False
        and observation["receipt_authorizes_execution"] is False)
