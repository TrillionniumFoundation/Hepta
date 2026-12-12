"""Bind explicitly named consumers to the observed strict HIA constructor.

The older proof, NDU and Q2 declarations remain exact. This layer recovers
their complete source bytes before selecting new typed product identities.
The original comparisons, publication names, limits and package domain remain.
Recorded component construction never qualifies a later complete release.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import gzip
import json
from pathlib import Path
import struct
from types import CodeType, FunctionType

from tools import hia_proof_constructor_successor as proof
from tools import hia_proof_consumer_successor as consumer
from tools import hia_current_depot_catalogs as depots
from tools import hia_ndu_constructor_successor as ndu
from tools import generate_hia_ndu_package_members as package_author
from tools.hia_audit_package_successor import project
from tools.hia_native_toolchain_binding import parse_graph, encode_graph

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_constructor_consumers.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = "constructor-dispatch-v99"
METADATA = "docs/HIA_CURRENT_CONSTRUCTOR_CONSUMERS_V1.json"
SOURCE_PROFILE = "docs/HIA_CURRENT_CONSTRUCTOR_CONSUMERS_SOURCE_V1.json"
SOURCE_PROFILE_PIN = {'bytes': 29496, 'sha256': '10983805900ade33584da6410e737f4d4b8b53b0f7cc98ae9a21644c2ce3dcea'}
EVIDENCE = "docs/hia_current_constructor_consumers_evidence/"
REPORT = EVIDENCE + "observation.json.gz"
CALLS = EVIDENCE + "native-calls.json.gz"
RANK_OBSERVATION = EVIDENCE + "rank-contract.json"
CONTEXT = EVIDENCE + "context-records.hiadat"
OBSERVER = "tools/build_hia_current_constructor_consumers.py"
REPORT_PIN = {"bytes": 20202, "sha256": "be0da71d45f208b5537f5e337c6962b72807d2cf24bb92facc2d85c52a306b4f"}
EXPANDED_PIN = {"bytes": 75049, "sha256": "1bb9e7d91964c66710dcee9815beaa7517e997dbc3a8efa863f96b8cacf27180"}
CALLS_PIN = {"bytes": 15562, "sha256": "57d52e782591197d7ad0990b3eb2c8cbd7f8f7bbf6828bc1db0f002f0993e227"}
CALLS_EXPANDED_PIN = {"bytes": 139633, "sha256": "910e56fff3a75bf1f8f302a57793bc6983894b381dc34421ea528c22148e4240"}
RANK_PIN = {"bytes": 18012, "sha256": "e97cb10f04a6eaf8e715d19c7f36b57305fce187688957f25af1a6a0bbae3630"}
PACKAGE_AUTHOR = "tools/generate_hia_ndu_package_members.py"
PACKAGE_AUTHOR_PIN = {"bytes": 15180, "sha256": "f3fdacc2b7bbcfc4370c1bc1429da2d98b6e8cc6752cffa21137d3a2217c607a"}
TABLE = "examples/hia_bootstrap/release_stage_sources.tsv"
TABLE_PIN = {"bytes": 122590, "sha256": "40f04a44f6c2aa772428da1559396bf45c9df06d234ce8b21eb6e7faaa08e204"}
HOST_SOURCES = ("hepta/hia_ndu_rank_native.py", "tools/hia_ndu_package.py",
                "tools/hia_ndu_release_members.py")
NATIVE_PATHS = (ndu.RANK, proof.RECIPE, consumer.GRAPH, ndu.GRAPH,
                depots.PROOF, depots.CONSTRUCTOR, ndu.PACKAGE_POLICY, TABLE)
PATHS = (*NATIVE_PATHS, *HOST_SOURCES)
FALSE_CLAIMS = ("historical_qualification_transferred", "current_source_qualified",
                "whole_cold_qualified", "whole_native_release_qualified",
                "installed_release_qualified", "worker_qualified")


def require(condition, message):
    if not condition:
        raise ValueError("current constructor consumers: " + message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def default_read(name):
    return (ROOT / name).read_bytes()


def checked_observation(read=default_read):
    packed, call_packed = read(REPORT), read(CALLS)
    require(pin(packed) == REPORT_PIN and pin(call_packed) == CALLS_PIN,
            "complete actual native observation archives differ")
    raw, call_raw = gzip.decompress(packed), gzip.decompress(call_packed)
    require(pin(raw) == EXPANDED_PIN and pin(call_raw) == CALLS_EXPANDED_PIN,
            "complete actual native observation bytes differ")
    record, calls = json.loads(raw), json.loads(call_raw)
    require(canonical(record) == raw and canonical(calls) == call_raw,
            "complete observation encoding differs")
    require(record["schema"] == "hepta.hia.current-constructor-consumers-observation.v1"
            and record["scope"] == "DEVELOPMENT_COMPONENT_CONSTRUCTION_ONLY"
            and record["source_head"] == "0ce63b2289828019a2f79bdc41562a1fde273fa1"
            and record["source_tree"] == "b53aebbb52788247e176f720232b6a1f8e42ec6d"
            and record["passed"] is True and record["source_and_seed_unchanged"] is True
            and record["original_ndu_consumer_assertions_retained"] is True
            and record["all_native_calls_returned"] is True
            and record["native_call_count"] == len(calls) == 202
            and len(record["captured_inputs"]) == 333
            and record["independent_constructor_builds"] == 2
            and record["independent_public_proof_builds"] == 2
            and record["independent_ndu_builds"] == 2
            and record["original_call_limit_seconds"] == 120
            and record["original_component_limit_seconds"] == 180,
            "actual complete construction domain differs")
    require(all(record[name] is False for name in (
                "historical_qualification_reused", "semantic_groups_rerun",
                "whole_cold_qualified", "whole_native_release_qualified",
                "installed_release_qualified", "worker_qualified")),
            "recorded component construction broadened its qualification")
    phases = ["constructor-and-public-proof-1", "constructor-and-public-proof-2",
              "ndu-discovery", "original-ndu-construction-1", "original-ndu-construction-2"]
    require([row["name"] for row in record["phases"]] == phases
            and all(row["passed"] is True and 0 <= row["seconds"] < 180
                    for row in record["phases"])
            and [row["ordinal"] for row in calls] == list(range(202))
            and all(row["status"] == "returned" and row["returncode"] == 0
                    and row["phase"] in phases and 0 <= row["seconds"] < 120
                    and row["stderr"] == pin(b"") and row["stdout"]["bytes"] > 0
                    for row in calls), "native calls, original phases or deadlines differ")
    require(pin(read(OBSERVER)) == record["observer"], "complete actual observer differs")
    rank_raw, context = read(RANK_OBSERVATION), read(CONTEXT)
    rank = json.loads(rank_raw)
    require(pin(rank_raw) == RANK_PIN == record["successor_rank_contract"]
            and canonical(rank) == rank_raw
            and record["previous_rank_contract"] == ndu.CURRENT_RANK
            and rank["predecessor_contract_sha256"] == ndu.CURRENT_RANK["sha256"]
            and pin(context) == rank["context_construction"]["immutable_records"]
            and len(context) == 192 and len(rank["source_files"]) == 89
            and rank["rank_roles"] == record["unchanged_rank_roles"]
            and len(rank["rank_roles"]) == 21,
            "complete actual NDU contract or context observation differs")
    require({role: {key: row[key] for key in ("bytes", "sha256")}
             for role, row in rank["products"].items()} == record["ndu_products"]
            and record["public_proof_products"]["hia-nominal-constructor"]
                == record["ndu_products"]["normalizer"],
            "current complete products disagree")
    return record, rank_raw


def metadata(read=default_read):
    record, rank_raw = checked_observation(read)
    old_raw, old = proof.metadata(read)
    value = {"schema": "hepta.hia.current-constructor-consumers.v1", "profile": PROFILE,
        "qualification_scope": "Observed component identities; every current consumer must reconstruct and compare its complete products. No later release qualification is inherited.",
        "historical_proof_declaration": {"path": proof.METADATA, **pin(old_raw)},
        "historical_rank_contract": deepcopy(record["previous_rank_contract"]),
        "observed_source": {"commit": record["source_head"], "tree": record["source_tree"]},
        "observation": {"path": REPORT, "compressed": REPORT_PIN, "expanded": EXPANDED_PIN},
        "native_calls": {"path": CALLS, "compressed": CALLS_PIN,
                         "expanded": CALLS_EXPANDED_PIN, "count": 202},
        "observer": {"path": OBSERVER, **record["observer"]},
        "current_products": deepcopy(record["public_proof_products"]),
        "ndu_products": deepcopy(record["ndu_products"]),
        "rank_contract": pin(rank_raw), "native_component_construction_observed": True,
        "independent_constructor_builds": 2, "independent_public_proof_builds": 2,
        "independent_ndu_builds": 2, "original_per_call_limit_seconds": 120,
        "original_component_limit_seconds": 180, "semantic_groups_rerun": False,
        **{name: False for name in FALSE_CLAIMS}}
    require({name for name in old["current_products"]
             if old["current_products"][name] != value["current_products"][name]}
            == {"hia-nominal-constructor", "hia-rank-public-proof.bin"},
            "constructor changed an independent complete proof product")
    return canonical(value)


def rank_boundary(before, after, record):
    require(pin(before) == ndu.CURRENT_RANK and pin(after) == RANK_PIN,
            "complete rank contract endpoints differ")
    old, new = json.loads(before), json.loads(after)
    expected = deepcopy(old)
    expected["predecessor_contract_sha256"] = pin(before)["sha256"]
    expected["qualification_scope"] = "Current strict constructor component observation only; no historical semantic, cold, ordinary release, installation or Worker qualification is transferred."
    for role in ("context", "normalizer", "proof"):
        expected["products"][role].update(record["ndu_products"][role])
    expected["current_construction"]["normalizer"] = record["ndu_products"]["normalizer"]
    expected["context_construction"]["context"] = record["ndu_products"]["context"]
    expected["context_construction"]["immutable_records"] = new["context_construction"]["immutable_records"]
    require(new == expected and old["source_files"] == new["source_files"]
            and old["rank_roles"] == new["rank_roles"],
            "constructor changed an independent NDU source, role, product or rule")


def proof_graph(raw, meta, products, read=default_read):
    require(pin(raw) == proof.CONSTANTS["graph_after"], "complete earlier proof graph differs")
    proof.predecessor(raw, read)
    publications, nodes = parse_graph(raw)
    result = list(nodes)
    for index, handle, product, field in (
            (909, 572, "hia-nominal-constructor", "bytes"),
            (912, 574, "hia-nominal-constructor", "sha256"),
            (918, 579, "hia-rank-public-proof.bin", "bytes"),
            (921, 581, "hia-rank-public-proof.bin", "sha256")):
        old = consumer.literal(proof.CONSTANTS["products"][product], field)
        require(nodes[index] == (12, handle, (), old), "typed original proof identity differs")
        result[index] = (12, handle, (), consumer.literal(products[product], field))
    old_metadata = read(proof.METADATA)
    require(nodes[934:942] == proof.metadata_nodes(old_metadata, nodes[926]),
            "complete earlier metadata capture and comparisons differ")
    name, path = Path(METADATA).name.encode("ascii"), METADATA.encode("ascii")
    payload = struct.pack("<3Q", 1, len(name), len(path)) + name + path
    result[934] = (*nodes[934][:3], payload)
    result[937] = (*nodes[937][:3], struct.pack("<Q", len(meta)))
    result[940] = (*nodes[940][:3], sha256(meta).digest())
    require(len(result) == len(nodes) == 943 and publications == 4
            and all(one[:3] == two[:3] for one, two in zip(nodes, result, strict=True))
            and [i for i, (one, two) in enumerate(zip(nodes, result, strict=True)) if one != two]
                == [909, 912, 918, 921, 934, 937, 940],
            "proof successor changed an operation, comparison, bound or publication")
    return encode_graph(publications, result)


def ndu_graph(raw, before_rank, after_rank):
    selected = ndu.load_profile(ROOT)
    require(pin(raw) == selected["ndu_graph_relation"]["after"],
            "complete earlier NDU graph differs")
    ndu.retained_graph(raw, "ndu_evaluator", profile=selected)
    old, new = json.loads(before_rank), json.loads(after_rank)
    publications, nodes = parse_graph(raw)
    result = list(nodes)
    for index, role in ((108, None), (688, "context"), (689, "normalizer"),
                        (690, "proof"), (1201, "context"), (1203, "normalizer"),
                        (1205, "proof"), (1209, None)):
        previous = sha256(before_rank).digest() if role is None else bytes.fromhex(old["products"][role]["sha256"])
        current = sha256(after_rank).digest() if role is None else bytes.fromhex(new["products"][role]["sha256"])
        require(nodes[index][0] in (9, 12) and nodes[index][3] == previous,
                "typed original NDU identity differs")
        result[index] = (*nodes[index][:3], current)
    require(publications == 8 and len(nodes) == len(result) == 1211
            and len(encode_graph(publications, result)) == len(raw),
            "NDU successor changed the original complete graph domain")
    return encode_graph(publications, result)


class _Source:
    def __init__(self, name, read):
        self.name, self.read = name, read

    def read_bytes(self):
        return self.read(self.name)


class _Root:
    """Explicit complete byte inputs for the retained development author."""
    def __init__(self, read):
        self.read = read

    def __truediv__(self, name):
        return _Source(str(name), self.read)


def package_policy(read, *, current):
    from hepta import hia_loaded_source as loaded
    raw = read(PACKAGE_AUTHOR)
    require(pin(raw) == PACKAGE_AUTHOR_PIN, "complete original NDU package author differs")
    compiled = compile(raw, package_author.__file__, "exec", dont_inherit=True)
    expected = {node.co_name: node for node in compiled.co_consts if type(node) is CodeType}
    namespace = dict(vars(package_author))
    namespace["RANK_PROFILE_PINS"] = dict(package_author.RANK_PROFILE_PINS,
                                         **{PROFILE: RANK_PIN["sha256"]})
    for name, value in vars(package_author).items():
        if type(value) is FunctionType and value.__globals__ is vars(package_author):
            require(name in expected and loaded._code_shape(value.__code__)
                    == loaded._code_shape(expected[name]), "loaded original package author differs: " + name)
            function = FunctionType(value.__code__, namespace, name, value.__defaults__, value.__closure__)
            function.__kwdefaults__ = value.__kwdefaults__
            namespace[name] = function
    profile = PROFILE if current else "constructor-identity-v98"
    rows = namespace["inventory"](_Root(read), profile=profile)
    require(len(rows) == 99 and sum(bool(row["destination"]) for row in rows) == 8,
            "complete original package domain differs")
    value = namespace["render_assembly"](namespace["document"](_Root(read), profile=profile)).encode("ascii")
    require(read(PACKAGE_AUTHOR) == raw and PROFILE not in package_author.RANK_PROFILE_PINS,
            "complete original package author or its globals changed")
    return value


def generate(previous, read=default_read):
    """Generate current bytes from separately labelled complete predecessors."""
    require(type(previous) is dict and set(previous) == set(PATHS)
            and all(type(value) is bytes for value in previous.values()),
            "all eleven complete predecessor sources are required")
    retained_ndu = ndu.load_profile(ROOT)
    for name in (ndu.RANK, ndu.GRAPH, ndu.PACKAGE_POLICY, *HOST_SOURCES):
        require(pin(previous[name]) == retained_ndu["source_relations"][name]["after"],
                "complete earlier NDU consumer source differs: " + name)
    record, rank_raw = checked_observation(read)
    meta = metadata(read)
    rank_boundary(previous[ndu.RANK], rank_raw, record)
    current = {METADATA: meta, ndu.RANK: rank_raw,
               proof.RECIPE: proof_graph(previous[proof.RECIPE], meta, record["public_proof_products"], read),
               consumer.GRAPH: consumer._replace(previous[consumer.GRAPH],
                    proof.CONSTANTS["products"][consumer.PRODUCT], record["public_proof_products"][consumer.PRODUCT]),
               ndu.GRAPH: ndu_graph(previous[ndu.GRAPH], previous[ndu.RANK], rank_raw)}
    consumer.predecessor(previous[consumer.GRAPH], read)
    for name in (depots.PROOF, depots.CONSTRUCTOR):
        depots.predecessor(name, previous[name], read)
        product = depots.ROWS[name]["product"]
        current[name] = depots._transform(previous[name], proof.CONSTANTS["products"][product],
                                           record["public_proof_products"][product])
        if name == depots.PROOF:
            depots._proof_author(current[name], record["public_proof_products"][product])
    old_read = lambda name: previous[name] if name in previous else read(name)
    new_read = lambda name: current[name] if name in current else old_read(name)
    require(package_policy(old_read, current=False) == previous[ndu.PACKAGE_POLICY],
            "complete earlier package policy does not reproduce")
    current[ndu.PACKAGE_POLICY] = package_policy(new_read, current=True)
    for name in HOST_SOURCES:
        old = previous[name]
        require(old.count(ndu.CURRENT_RANK["sha256"].encode()) == 1,
                "one exact earlier host contract selector required: " + name)
        current[name] = old.replace(ndu.CURRENT_RANK["sha256"].encode(), RANK_PIN["sha256"].encode(), 1)
    table = previous[TABLE]
    old_row = ("resource\t18\t" + proof.METADATA + "\n").encode("ascii")
    new_row = ("resource\t18\t" + METADATA + "\n").encode("ascii")
    require(pin(table) == TABLE_PIN and table.count(old_row) == 1 and new_row not in table,
            "complete earlier release source table differs")
    current[TABLE] = table.replace(old_row, new_row, 1)
    require(set(current) == {*PATHS, METADATA}, "complete generated consumer source domain differs")
    return current


def source_profile(read=default_read):
    require(read(SELF) == EXECUTED_SOURCE, "executing complete consumer selector differs")
    raw = read(SOURCE_PROFILE)
    require(SOURCE_PROFILE_PIN is not None and pin(raw) == SOURCE_PROFILE_PIN,
            "complete constructor-consumer source profile differs")
    value = json.loads(raw)
    require(canonical(value) == raw and value["schema"] == "hepta.hia.current-constructor-consumer-sources.v1"
            and value["profile"] == PROFILE and set(value["relations"]) == set(PATHS)
            and set(value["additions"]) == {METADATA}
            and value["package_inputs"] == 99 and value["package_publications"] == 8
            and value["rank_source_files"] == 89 and value["rank_roles"] == 21
            and all(value[name] is False for name in (*FALSE_CLAIMS,
                "native_operations_removed", "native_comparisons_removed", "native_limits_changed")),
            "complete consumer source profile domain or scope differs")
    return value


def predecessors(read=default_read):
    selected = source_profile(read)
    current = {name: read(name) for name in (*PATHS, METADATA)}
    previous = {name: project(current[name], row, reverse=True)
                for name, row in selected["relations"].items()}
    require(pin(current[METADATA]) == selected["additions"][METADATA],
            "complete current native metadata differs")
    regenerated = generate(previous, read)
    require(regenerated == current and all(project(previous[name], selected["relations"][name], reverse=False)
            == current[name] for name in PATHS), "complete consumer source inverse or author replay differs")
    for name, raw in current.items():
        require(read(name) == raw, "physical consumer input changed during selection: " + name)
    return previous, selected
