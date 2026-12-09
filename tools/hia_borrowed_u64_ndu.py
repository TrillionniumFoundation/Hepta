"""Exact NDU package identity successor for the HIA borrowed-u64 error role.

The complete retained contract, source bytes, and release graph are recovered
before any old reader is used. The physical current inputs remain captured by
the caller. These data relations do not supply native execution evidence.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_borrowed_u64_ndu.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = "docs/HIA_NATIVE_BORROWED_U64_NDU_PACKAGE_V1.json"
PROFILE_PIN = {'bytes': 67690, 'sha256': '95f2cede06ca1f9555e94d89db57e2eb1f71d550573968c92f29bbf691750c40'}
RANK = "docs/HIA_NATIVE_NDU_RANK_BUILD.json"
CURRENT_RANK = {"bytes": 18096, "sha256": "1ae0f205cec0fb78f74d27a3f04b7505044fba99d741071ed5a0a22a033c3044"}
PREVIOUS_RANK = {"bytes": 18096, "sha256": "d8197dbc670c6d316e49025070d0584aab5895c8d063e7467253476d1228ee76"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable NDU source bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def profile(read):
    from tools.hia_darwin_authoring_templates import bind_reader
    bind_reader(read)
    require(read(SELF) == EXECUTED_SOURCE, "executing NDU successor source differs")
    raw = read(PROFILE)
    require(pin(raw) == PROFILE_PIN, "complete NDU successor profile differs")
    value = json.loads(raw)
    require(value["schema"] == "hepta.hia.borrowed-u64-ndu-package-successor.v1"
            and value["source_count"] == 89 and value["source_and_contract_count"] == 91
            and value["package_input_count"] == 99 and value["native_member_count"] == 8
            and value["rank_role_count"] == 21 and value["changed_roles"] == ["r19"]
            and value["changed_products"] == ["engine"]
            and all(value[key] is False for key in (
                "inventory_membership_changed", "native_execution_claimed", "whole_native_delivery_qualified")),
            "NDU successor domain or qualification scope differs")
    rank = value["rank_contract"]
    require(rank["path"] == RANK and rank["before"] == PREVIOUS_RANK
            and rank["after"] == CURRENT_RANK and len(rank["edits"]) == 12,
            "complete NDU contract successor differs")
    record = value["construction"]
    evidence_raw = read(record["path"])
    require(pin(evidence_raw) == {key: record[key] for key in ("bytes", "sha256")},
            "complete NDU native component construction record differs")
    evidence = json.loads(evidence_raw)
    require(evidence["schema"] == "hepta.hia.borrowed-u64-native-construction.v1"
            and evidence["native_rank"]["passed"] is True
            and evidence["native_rank"]["prior_contract"] == PREVIOUS_RANK
            and evidence["native_rank"]["successor_contract"] == CURRENT_RANK
            and evidence["native_rank"]["changed_complete_roles"] == ["r19"]
            and evidence["native_rank"]["unchanged_complete_roles"] == 20
            and evidence["whole_cold_qualified"] is False
            and evidence["whole_release_qualified"] is False,
            "NDU construction record changed its bounded claim")
    require(value["ndu_graph_relation"] == evidence["ndu_graph_relation"],
            "NDU source graph differs from actual component construction")
    return value


def _replace(value, path, expected, replacement):
    require(type(path) is list and path, "one exact NDU contract field required")
    target = value
    for key in path[:-1]:
        target = target[key]
    require(target[path[-1]] == expected and type(target[path[-1]]) is type(expected),
            "NDU contract field differs at its exact successor boundary")
    target[path[-1]] = deepcopy(replacement)


def contract_predecessor(raw, selected):
    row = selected["rank_contract"]
    require(pin(raw) == row["after"], "complete current NDU u64 contract differs")
    current = json.loads(raw)
    require(canonical(current) == raw, "current NDU contract encoding differs")
    previous = deepcopy(current)
    for edit in reversed(row["edits"]):
        _replace(previous, edit["path"], edit["after"], edit["before"])
    before = canonical(previous)
    require(pin(before) == row["before"], "complete retained NDU contract inverse differs")
    replay = deepcopy(previous)
    for edit in row["edits"]:
        _replace(replay, edit["path"], edit["before"], edit["after"])
    require(canonical(replay) == raw, "complete NDU contract forward replay differs")
    require(set(previous["source_files"]) == set(current["source_files"])
            and len(current["source_files"]) == 89
            and len(current["rank_roles"]) == 21 and len(current["products"]) == 5
            and {key for key in previous["products"] if previous["products"][key] != current["products"][key]} == {"engine"}
            and [one["role"] for one, two in zip(previous["rank_roles"], current["rank_roles"], strict=True) if one != two] == ["r19"]
            and {name for name in previous["source_files"] if previous["source_files"][name] != current["source_files"][name]} == set(selected["source_relations"]),
            "NDU successor changed an undeclared source, role or product")
    return before


def source_predecessor(raw, relation):
    require(pin(raw) == relation["after"], "complete current NDU implementation source differs")
    original = bytearray()
    end = 0
    for change in relation["splices"]:
        offset = change["offset"]
        before, after = change["before"].encode(), change["after"].encode()
        current = end + offset - len(original) if type(offset) is int else -1
        require(type(offset) is int and offset >= len(original) and current >= end
                and before != after and raw[current:current + len(after)] == after,
                "NDU source differs at its complete reviewed splice")
        original.extend(raw[end:current])
        original.extend(before)
        end = current + len(after)
    original.extend(raw[end:])
    result = bytes(original)
    require(pin(result) == relation["before"], "complete original NDU source inverse differs")
    replay = result
    for change in reversed(relation["splices"]):
        at, before, after = change["offset"], change["before"].encode(), change["after"].encode()
        require(replay[at:at + len(before)] == before, "NDU source forward anchor differs")
        replay = replay[:at] + after + replay[at + len(before):]
    require(replay == raw, "complete current NDU source forward replay differs")
    return result


def predecessors(read):
    """Capture current inputs and return only explicitly labelled prior data."""
    selected = profile(read)
    retained = selected["retained_compiler_reader"]
    reader_raw = read(retained["path"])
    functions = [node for node in ast.parse(reader_raw).body
                 if isinstance(node, ast.FunctionDef) and node.name == retained["function"]]
    require(len(functions) == 1, "complete retained NDU reader inventory differs")
    node = functions[0]
    body = b"".join(reader_raw.splitlines(keepends=True)[node.lineno - 1:node.end_lineno])
    require(pin(body) == {key: retained[key] for key in ("bytes", "sha256")},
            "complete original NDU compiler reader body differs")
    for name, row in selected["host_sources"].items():
        current_host = read(name)
        before, after = row["before_literal"].encode(), row["after_literal"].encode()
        require(pin(current_host) == row["after"] and current_host.count(after) == row["count"],
                "complete current NDU host source differs")
        original_host = current_host.replace(after, before)
        require(pin(original_host) == row["before"]
                and original_host.count(before) == row["count"]
                and original_host.replace(before, after) == current_host,
                "complete original NDU host source inverse differs")
    raw = read(RANK)
    previous = {RANK: contract_predecessor(raw, selected)}
    current = json.loads(raw)
    for name, relation in selected["source_relations"].items():
        actual = read(name)
        require(current["source_files"][name] == pin(actual)["sha256"],
                "NDU current source is outside its complete contract")
        previous[name] = source_predecessor(actual, relation)
    return previous, selected


def inventory_successor(previous, selected):
    """Advance fixed identities, retaining every package name and old relation."""
    result = deepcopy(previous)
    domain = result["inventory"]
    require(domain["ndu_contracts"][1] == {"path": RANK, "sha256": PREVIOUS_RANK["sha256"]}
            and domain["ndu_fixed_sources"][RANK] == PREVIOUS_RANK["sha256"]
            and len(domain["ndu_fixed_sources"]) == 91 and len(domain["ndu_native_members"]) == 8,
            "complete retained NDU inventory differs before u64 succession")
    domain["ndu_contracts"][1]["sha256"] = CURRENT_RANK["sha256"]
    domain["ndu_fixed_sources"][RANK] = CURRENT_RANK["sha256"]
    for name, row in selected["source_relations"].items():
        require(domain["ndu_fixed_sources"][name] == row["before"]["sha256"],
                "retained NDU source identity differs")
        domain["ndu_fixed_sources"][name] = row["after"]["sha256"]
    result["ndu_borrowed_u64_successor"] = {
        "schema": selected["schema"], "profile": dict(PROFILE_PIN),
        "previous_contract": dict(PREVIOUS_RANK), "current_contract": dict(CURRENT_RANK),
        "changed_sources": sorted(selected["source_relations"]),
        "changed_roles": ["r19"], "changed_products": ["engine"],
        "inventory_membership_changed": False, "native_execution_claimed": False,
        "whole_native_delivery_qualified": False,
    }
    return result


def graph_predecessor(recipe, *, read=None):
    """Recover the exact preceding complete 1211-node/eight-publication DAG."""
    selected = profile(read or (lambda name: (ROOT / name).read_bytes()))
    relation = selected["ndu_graph_relation"]
    raw = recipe.binary()
    if pin(raw) == relation["before"]:
        return deepcopy(recipe)
    require(pin(raw) == relation["after"] and len(recipe.nodes) == relation["nodes"]
            and len(recipe.published) == relation["publications"],
            "complete current NDU graph differs")
    prior = deepcopy(recipe)
    for edit in relation["edits"]:
        expected = (edit["operation"], edit["handle"], tuple(edit["args"]), bytes.fromhex(edit["after_hex"]))
        require(prior.nodes[edit["node"]] == expected, "typed current NDU graph identity differs")
        prior.nodes[edit["node"]] = (*expected[:3], bytes.fromhex(edit["before_hex"]))
    require(pin(prior.binary()) == relation["before"], "complete original NDU graph inverse differs")
    replay = deepcopy(prior)
    for edit in relation["edits"]:
        op, handle, args, _ = replay.nodes[edit["node"]]
        replay.nodes[edit["node"]] = (op, handle, args, bytes.fromhex(edit["after_hex"]))
    require(replay.binary() == raw and recipe.binary() == raw,
            "complete current NDU graph forward replay differs")
    return prior


def consumer_predecessor(name, raw, read):
    """Recover one complete prior reader without changing captured source data."""
    from tools.hia_darwin_authoring_templates import predecessor
    physical = raw
    if name in ('MANIFEST.in', 'tests/test_hia_agent_installed_resources.py'):
        raw = predecessor(name, raw)
    selected = profile(read)
    row = selected['consumer_source_relations'][name]
    if pin(raw) != row['after']:
        return raw, None
    previous = source_predecessor(raw, row)
    return previous, {
        'path': name, 'complete_physical_current': pin(physical),
        'complete_retained_comparison': pin(previous),
        'profile': {'path': PROFILE, **PROFILE_PIN},
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False,
        'current_product_execution_qualified': False,
        'whole_native_stack_qualified': False,
    }


def current_package_inventory(root, current_expected, *, take=Path.read_bytes):
    """Add the exact declared AArch64 input to the retained complete inventory."""
    from tests import hia_installed_resource_history as history
    capture = history._Capture(root, take)
    try:
        selected = profile(capture.read)
        row = selected['aarch64_resource_successor']
        require(row['resource'] == 'examples/hia_bootstrap/selfhost_aarch64.hepta'
                and row['producer'] == 'hepta/hia_agent_contract.py'
                and row['baseline_before'] == 407 and row['baseline_after'] == 408
                and row['complete_before'] == 494 and row['complete_after'] == 495
                and row['native_architecture_qualification_claimed'] is False,
                'current AArch64 resource successor domain differs')
        require(pin(capture.read(row['producer'])) == row['producer_pin'],
                'complete current package resource producer differs')
        require(history._literal(capture, row['producer'], 'COMPILER_BUILD_FILES') == (
            'examples/hia_bootstrap/core_json_cli_packer.hepta', row['resource']),
            'current compiler resource roles differ')
        physical = capture.read(row['resource'])
        require(pin(physical) == row['resource_pin'],
                'complete current AArch64 compiler resource differs')
        manifest = json.loads(capture.read('docs/HIA_SELFHOST_CORE_SUPPORT.json'))
        package_manifest = capture.read('MANIFEST.in')
        from tools.hia_darwin_authoring_templates import predecessor
        retained_manifest = predecessor('MANIFEST.in', package_manifest)
        require(row['in_native_source_authority'] is False
                and row['resource'] not in manifest['source_identity']['files']
                and pin(retained_manifest) == selected['consumer_source_relations']['MANIFEST.in']['after']
                and package_manifest.decode().splitlines().count(
                    'include ' + row['resource']) == 1,
                'AArch64 development resource membership differs')
        frozen = history._current(capture.read(history.CURRENT_FIXTURE))['inventory']
        previous_baseline = set(frozen['baseline']['names'])
        previous_complete = set(frozen['complete']['names'])
        require(row['resource'] not in previous_complete
                and len(previous_baseline) == row['baseline_before']
                and len(previous_complete) == row['complete_before']
                and set(current_expected) == previous_baseline | {row['resource']},
                'complete current package baseline differs from its exact one-resource successor')
        def captured_take(path):
            return capture.read(str(Path(path).relative_to(capture.root)))
        sources, images, complete = history.reviewed_inventory(
            root, previous_baseline, take=captured_take)
        require(complete == previous_complete,
                'complete retained package inventory changed during current admission')
        current = complete | {row['resource']}
        require(len(current) == row['complete_after']
                and current - complete == {row['resource']},
                'current package resource addition differs')
        from tools.hia_darwin_authoring_templates import (
            SOURCE_INPUT_PRODUCER, SOURCE_INPUT_RESOURCE, SOURCE_INPUT_RESOURCE_PIN,
            source_input_source_predecessor, nominal_resource_views)
        producer = capture.read(SOURCE_INPUT_PRODUCER)
        source_input_source_predecessor(SOURCE_INPUT_PRODUCER, producer)
        retained_nominal, actual_nominal = nominal_resource_views(producer)
        require(len(retained_nominal) == 10 and len(actual_nominal) == 11
                and set(actual_nominal) - set(retained_nominal) == {SOURCE_INPUT_RESOURCE},
                'complete current nominal source-input domain differs')
        current_source = capture.read(SOURCE_INPUT_RESOURCE)
        require(pin(current_source) == SOURCE_INPUT_RESOURCE_PIN
                and manifest['source_identity']['files'].get(SOURCE_INPUT_RESOURCE)
                    == SOURCE_INPUT_RESOURCE_PIN['sha256']
                and package_manifest.decode().splitlines().count(
                    'include ' + SOURCE_INPUT_RESOURCE) == 1,
                'complete current source-input resource custody differs')
        require(SOURCE_INPUT_RESOURCE not in current
                and SOURCE_INPUT_RESOURCE not in sources
                and len(sources) == 104 and len(current) == 495,
                'retained package inventory differs before its one-resource addition')
        sources = (*sources, SOURCE_INPUT_RESOURCE)
        current = current | {SOURCE_INPUT_RESOURCE}
        require(len(sources) == 105 and len(current) == 496,
                'complete current source-input package inventory differs')
        return sources, images, current
    finally:
        capture.verify()


def extend_caller_profile(previous, read):
    """Declare current package inputs after verifying both whole source relations."""
    from tools.hia_darwin_authoring_templates import (
        predecessor, extend_profile, SOURCE_INPUT_CALLER)
    physical = read('MANIFEST.in')
    prior = predecessor('MANIFEST.in', physical)
    physical_caller = read(SOURCE_INPUT_CALLER)
    prior_caller = predecessor(SOURCE_INPUT_CALLER, physical_caller)
    def retained_read(name):
        if name == 'MANIFEST.in':
            return prior
        if name == SOURCE_INPUT_CALLER:
            return prior_caller
        return read(name)
    retained = _extend_retained_caller_profile(previous, retained_read)
    result = extend_profile(retained, physical)
    require(result['current_resource_caller'] == pin(prior_caller),
            'source-input caller endpoint differs from the retained NDU relation')
    result['current_resource_caller'] = pin(physical_caller)
    result['source_input_package_successor']['consumer_source_relation'] = {
        'path': SOURCE_INPUT_CALLER,
        'complete_physical_current': pin(physical_caller),
        'complete_retained_comparison': pin(prior_caller),
        'complete_inverse_and_forward_replay_verified': True,
    }
    return result


def _extend_retained_caller_profile(previous, read):
    """Original NDU addition over its explicitly recovered prior manifest."""
    selected = profile(read)
    result = deepcopy(previous)
    for name, field in (('MANIFEST.in', 'current_manifest'),
                        ('tests/test_hia_agent_installed_resources.py', 'current_resource_caller')):
        row = selected['consumer_source_relations'][name]
        require(result[field] == row['before'],
                'complete retained caller profile endpoint differs')
        raw = read(name)
        source_predecessor(raw, row)
        result[field] = dict(row['after'])
    added = selected['additional_sdist_support']
    require(type(added) is list and added == sorted(set(added))
            and not set(added).intersection(result['additional_sdist_support'])
            and not set(added).intersection(result['original_sdist_support']),
            'current package support source domain differs')
    manifest = read('MANIFEST.in').decode().splitlines()
    old_manifest = source_predecessor(read('MANIFEST.in'),
        selected['consumer_source_relations']['MANIFEST.in']).decode().splitlines()
    require(manifest == old_manifest + ['include ' + name for name in added]
            and all(manifest.count('include ' + name) == 1 for name in added),
            'complete source manifest differs from its exact support additions')
    result['additional_sdist_support'] += added
    result['package_input_successor'] = {
        'profile': {'path': PROFILE, **PROFILE_PIN},
        'additional_sdist_support': list(added),
        'complete_inverse_and_forward_replay_verified': True,
        'native_execution_claimed': False,
    }
    return result
