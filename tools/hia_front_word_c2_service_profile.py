"""Explicit service-resource successor of the complete 1910-source C2 profile.

The added resource is already a declared installed-package implementation.
This profile admits exactly its one canonical authority entry. Removing that
entry must recover every byte of the existing 1910-source authority. The
original construction function, seven stages and all native limits are used in
a private scope; no original profile's accepted input domain is enlarged.
"""
from __future__ import annotations

import ast
import copy
import json
from pathlib import Path

from tools import hia_front_word_c2_profile as prior

PROFILE = "inline-read-guarded-word-c2-service-v1"
AUTHORITY_PROFILE = "inline-read-guarded-word-c2-service-1911"
AUTHORITY = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
SERVICE = "examples/hia_bootstrap/service_bootstrap_word.hepta"
PRIOR_AUTHORITY_PIN = (115086, "6c78183b76f8e322552a43a31c5be2a3fa9cafd94ec64a939c06411d5e377e45")
AUTHORITY_PIN = (115145, "1f30383fb4fe89048a101bad22135d5bee8a5aeec080f05ec9911e6c3a837c48")
PRIOR_PROFILE_PIN = (11270, "ea06cb90918e7301f126a71a5cbadf5633994060b59258d58a5a374780fd71ee")
PRIOR_PREPARATION_PIN = (4993, "cbae3bf83f953abef9d314b75b030b46ebf96a1904e8e18f0c81dcc428128b42")
PRIOR_CAPTURE_PIN = (2815, "7e28019baafa04708adda5c97ed0cebe57234f79dea4def6d58e136feba0f3bd")
PRIOR_PRODUCTS_PIN = (20380, "ddbbb3c92d34f0b9dc8dc75ea3d89f3b02975327c8ef6c5d49ee64290243f9a7")
require, pin = prior.require, prior.pin


def encoded(value):
    return (json.dumps(value, indent=2) + "\n").encode()


def inverse_authority(raw):
    """Return the exact 1910-source predecessor of this exact 1911 successor."""
    require(type(raw) is bytes and pin(raw) == AUTHORITY_PIN,
            "unreviewed complete service source authority")
    value = json.loads(raw)
    require(type(value) is dict and set(value) == {"schema", "paths"}
            and value["schema"] == "hepta.hia.native-source-authority.v1",
            "service source authority shape differs")
    paths = value["paths"]
    require(type(paths) is list and len(paths) == 1911
            and all(type(path) is str for path in paths)
            and paths == sorted(set(paths)) and paths.count(SERVICE) == 1
            and encoded(value) == raw, "service source authority canonical domain differs")
    parent = encoded(dict(value, paths=[path for path in paths if path != SERVICE]))
    require(pin(parent) == PRIOR_AUTHORITY_PIN and prior.compose_authority(parent) == parent,
            "complete 1910-source authority inverse differs")
    require(encoded(dict(json.loads(parent), paths=sorted([*json.loads(parent)["paths"], SERVICE]))) == raw,
            "complete service authority forward replay differs")
    return parent


def compose_authority(raw):
    require(type(raw) is bytes, "complete immutable source authority required")
    if pin(raw) == AUTHORITY_PIN:
        inverse_authority(raw)
        return raw
    require(pin(raw) == PRIOR_AUTHORITY_PIN and prior.compose_authority(raw) == raw,
            "explicit complete 1910-source authority required")
    value = json.loads(raw)
    require(SERVICE not in value["paths"], "service source already belongs to predecessor")
    result = encoded(dict(value, paths=sorted([*value["paths"], SERVICE])))
    require(inverse_authority(result) == raw, "service source authority composition differs")
    return result


def retained_function(module, name, expected_pin, overrides=None):
    """Compile one complete unchanged function under explicit private bindings."""
    raw = Path(module.__file__).read_bytes()
    require(pin(raw) == expected_pin, "complete retained author changed: " + module.__name__)
    tree = ast.parse(raw)
    functions = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name]
    require(len(functions) == 1, "complete retained function inventory differs: " + name)
    scope = dict(vars(module))
    scope.update(overrides or {})
    exec(compile(ast.fix_missing_locations(ast.Module(body=functions, type_ignores=[])),
                 "<service-profile-retained-" + name + ">", "exec"), scope)
    return scope[name]


def replace_constants(tree, replacements):
    """Make a bounded selection and prove the entire original AST is restored."""
    original = copy.deepcopy(tree)
    selected = copy.deepcopy(tree)
    for old, new, count in replacements:
        matches = [node for node in ast.walk(selected) if isinstance(node, ast.Constant)
                   and type(node.value) is type(old) and node.value == old]
        require(len(matches) == count, "service profile constant selection inventory differs")
        for node in matches:
            node.value = new
    restored = copy.deepcopy(selected)
    for old, new, count in reversed(replacements):
        matches = [node for node in ast.walk(restored) if isinstance(node, ast.Constant)
                   and type(node.value) is type(new) and node.value == new]
        require(len(matches) == count, "service profile constant inverse inventory differs")
        for node in matches:
            node.value = old
    require(ast.dump(restored, include_attributes=False) == ast.dump(original, include_attributes=False),
            "whole retained author AST inverse differs")
    return selected


def generate(root=prior.original.ROOT, entry=True):
    # The unchanged function still validates all predecessor author bytes,
    # actual phase plans, original graph topology and every import bound.
    return retained_function(prior, "generate", PRIOR_PROFILE_PIN,
                             {"compose_authority": compose_authority, "PROFILE": PROFILE})(root, entry=entry)
