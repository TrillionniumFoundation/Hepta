"""Strict native-v2 cold report admission for development component builders.

This gate admits the HIA qualification's native source domain.  It does not
turn host authoring files into cold-qualified sources or manufacture the
legacy Python-isolation checks.  Physical phase archives are checked by the
native cold chain before it publishes a report.
"""
from hashlib import sha256
import json
import re


SCHEMA = "hepta.hia.selfhost-cold-replay.v2"
STATUS = "NATIVE_COLD_SELFHOST_REPLAY_PASS"
_NEGATIVE_ZERO = object()


def read_json(raw, *, native_integer_tokens=False):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate native cold field: " + key)
            result[key] = value
        return result

    def invalid(value):
        raise ValueError("non-JSON number in native cold report: " + value)

    def integer_token(value):
        # Native integer_field reads unsigned decimal tokens. Preserve the one
        # signed integer spelling that int() would otherwise fold into range.
        return _NEGATIVE_ZERO if value == "-0" else int(value)

    options = {"parse_int": integer_token} if native_integer_tokens else {}
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid, **options)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def digest(value):
    return (type(value) is str and value != "0" * 64
            and re.fullmatch(r"[0-9a-f]{64}", value) is not None)


def admit_native_report(compiler_bytes, cold_bytes, *, contract, sources,
                        observer_bytes):
    """Check all native-v2 fields against the current validated contract.

    The caller supplies independently read current source and observer bytes;
    no report field can select a weaker contract, profile, catalog or budget.
    """
    report = read_json(cold_bytes, native_integer_tokens=True)
    require(type(report) is dict and report.get("schema") == SCHEMA
            and report.get("status") == STATUS,
            "a completed native-v2 cold qualification is required")
    # The top-level HIA zero_integer intentionally accepts both 0 and -0;
    # phase exits and resource counters instead use unsigned integer_field.
    require(report.get("returncode") is _NEGATIVE_ZERO
            or integer(report.get("returncode"), 0, 0), "native cold exit is not zero")
    require(report.get("profile") == contract["profile"]
            and report.get("source_manifest") == sources,
            "native cold source/profile identity differs from current source")
    metadata = contract["native_cold_qualification"]
    require(metadata["schema"] == SCHEMA,
            "current contract does not declare the native cold domain")
    require(metadata["qualification_wall_limit_seconds"] == 180
            and metadata["cleanup_wall_limit_seconds"] == 3,
            "current native qualification limits changed")
    checks = report.get("checks")
    require(type(checks) is dict and len(checks) == 14
            and set(checks) == set(metadata["checks"])
            and all(value is True for value in checks.values()),
            "all fourteen exact native cold checks must pass")
    require(integer(report.get("qualification_wall_limit_seconds"), 180, 180)
            and integer(report.get("cleanup_wall_limit_seconds"), 3, 3)
            and integer(report.get("nested_wall_elapsed_ns"), 1, 180_000_000_000)
            and integer(report.get("cleanup_wall_elapsed_ns"), 0, 3_000_000_000),
            "native cold exceeded the unchanged 180+3 second limits")
    require(type(compiler_bytes) is bytes and 0 < len(compiler_bytes) <= 1_048_576,
            "invalid native cold compiler extent")
    compiler_sha = sha256(compiler_bytes).hexdigest()
    generations = report.get("generation_sha256")
    require(type(generations) is list and generations == [compiler_sha] * 3,
            "three native cold generations must match the selected compiler")
    modified = report.get("modified_generation_sha256")
    require(type(modified) is list and len(modified) == 3
            and all(digest(value) for value in modified)
            and modified[0] != modified[1] == modified[2]
            and modified[2] != compiler_sha and digest(report.get("seed_sha256")),
            "native modified-source self-hosting relationship failed")
    require(type(observer_bytes) is bytes and len(observer_bytes) == 1107
            and report.get("native_flat_observer_hex") == observer_bytes.hex(),
            "native cold observer differs from the independent ABI reference")
    limits = {"phase_workers": 2, "archive_workers": 1,
              "max_pending_archives": 2, "max_unsealed_phases": 4}
    peaks = {"peak_phase_workers": (1, 2), "peak_archive_workers": (1, 1),
             "peak_pending_archives": (0, 2), "peak_unsealed_phases": (1, 4)}
    scheduler = report.get("scheduler")
    require(metadata["scheduler"] == limits and type(scheduler) is dict
            and set(scheduler) == set(limits) | set(peaks)
            and all(integer(scheduler[name], value, value)
                    for name, value in limits.items())
            and all(integer(scheduler[name], *bounds) for name, bounds in peaks.items()),
            "native cold scheduler bounds or observed peaks differ")
    families = {"capacity", "cfg", "elf", "chain", "owned", "bulk", "loan",
                "resource", "tail", "select", "effects", "multi", "keyword",
                "signed", "scalar-casts", "explicit-traps", "cli", "names", "exports"}
    actual_families = report.get("qualification_families")
    require(type(actual_families) is dict and set(actual_families) == families
            and all(type(row) is dict and set(row) == {"original", "modified"}
                    and row["original"] is True and row["modified"] is True
                    for row in actual_families.values()),
            "all nineteen qualification families must pass with both compilers")
    entries = metadata["phase_plan_catalog"]
    catalog = {row["id"]: row for row in entries}
    phases = report.get("phases")
    require(len(catalog) == len(entries) == 60 and type(phases) is list
            and len(phases) == 60, "complete sixty-phase native catalog required")
    seen, base_seen = set(), False
    for row in phases:
        require(type(row) is dict and type(row.get("id")) is str,
                "invalid native phase record")
        identity = row["id"]
        require(identity in catalog and identity not in seen,
                "missing, foreign or duplicated native phase")
        expected = catalog[identity]
        seen.add(identity)
        require(all(row.get(key) == expected[key]
                    for key in ("kind", "family", "label", "plan_sha256"))
                and integer(row.get("node_count"), expected["node_count"], expected["node_count"])
                and integer(row.get("nodes_retained"), expected["node_count"], expected["node_count"])
                and integer(row.get("returncode"), 0, 0)
                and row.get("cleanup_complete") is True and row.get("sealed") is True
                and digest(row.get("journal_sha256")) and digest(row.get("archive_sha256")),
                "native phase plan, retained nodes, archive or cleanup differs: " + identity)
        if row["kind"] == "reference":
            require(not base_seen, "native reference was not before B0")
        elif row["kind"] == "base":
            require(not base_seen, "native base phase repeated")
            base_seen = True
        elif row["kind"] == "qualification":
            require(base_seen, "native qualification preceded its compiler generations")
        else:
            raise ValueError("unknown native phase kind")
    require(base_seen and seen == set(catalog), "native phase catalog is incomplete")
    return sources


# This installed sibling retains the original admission functions above verbatim.
# The literal observer and its complete construction below are the unchanged
# independent reference used by the development admission reader.
import struct

ADAPTER = bytes.fromhex(
    '48833c24010f858a0300004881ec00010000bf0400000031f6b89d0000000f05'
    '4885c00f8565030000bf03000000b89d0000000f054885c00f8550030000bf04'
    '00000031f6e8c7020000bf00000000be0a000000e8b8020000bf09000000be00'
    '000010e8a9020000bf03000000be00008000e89a020000bf01000000be000000'
    '01e88b020000bf07000000be20000000e87c020000be00006000e89502000049'
    '89c431db31c031ff498d341cba390050004829da0f054883f8fc74e84885c00f'
    '88c902000074124801c34881fb380050000f87b0020000ebcb4883fb380f829d'
    '02000048b84849414f42533032493904240f8589020000498b4424084885c00f'
    '847b020000483d000040000f876f0200004889442410498b4c24104881f90000'
    '10000f875802000048894c24184801c84883c0384839d80f8543020000498b44'
    '2418483d000010000f87320200004889442420498b442420483d000010000f87'
    '1c020000488944242849817c2428ff0000000f8708020000498b4424304883f8'
    'ff74164883f8030f82f3010000483dffffff7f0f87e7010000488b742410e891'
    '0100004989c54889c7498d742438488b4c2410fcf3a44c89ef488b742410ba05'
    '000000b80a0000000f054885c00f85bb010000be00001000e8570100004989c7'
    '488b7424204885f6750348ffc64d8b4424304983f8ff7516e8370100004989c6'
    '4c89f7488b4c2420b0a5f3aaeb2631ffba0300000041ba010000004531c9b809'
    '0000000f05483d01f0ffff0f835d0100004989c64c89ff488b4c2428418a4424'
    '28f3aabf01000000488d742440b8e40000000f054885c00f8531010000488b7c'
    '2410498d7c3c38488b7424184c89f2488b4c24204d89f84c8b4c242841ffd548'
    '89442468bf01000000488d742450b8e40000000f054885c00f85f0000000488b'
    '442450482b4424404869c000ca9a3b4803442458482b442448488944247048b8'
    '4849414f425230324889442460488d742460ba18000000e87f000000488b7424'
    '10498d743438488b542418e86b0000004c89f6488b542420e85e0000004c89fe'
    '488b542428e85100000031ffe98900000048897424f048897424f889fe31ff48'
    '8d5424f04531d2b82e0100000f054885c0755bc331ffba0300000041ba220000'
    '0049c7c0ffffffff4531c9b8090000000f05483d01f0ffff7334c34885d2741f'
    'b801000000bf010000000f054883f8fc74e94885c07e174801c64829c2ebdcc3'
    'bf02000000eb13bf03000000eb0cbf04000000eb05bf40000000b83c0000000f'
    '050f0b'
)

def reference_image():
    size = 176 + len(ADAPTER)
    header = b'\x7fELF\x02\x01\x01' + bytes(9)
    header += struct.pack('<HHIQQQIHHHHHH', 2, 62, 1, 0x400000 + 176, 64, 0, 0, 64, 56, 2, 0, 0, 0)
    header += struct.pack('<IIQQQQQQ', 1, 5, 0, 0x400000, 0x400000, size, size, 4096)
    header += struct.pack('<IIQQQQQQ', 0x6474e551, 6, 0, 0, 0, 0, 0, 16)
    return header + ADAPTER


CONTRACT_SOURCE = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
METADATA_SOURCE = 'docs/HIA_NATIVE_SELFHOST_METADATA.json'
AUTHORITY_SOURCE = 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
METADATA_SHA256 = '6b83f6206d4a6acb1fcf59b028ec6f702487fdf3dcdc171cf9a17ac2010adc8d'
ORIGINAL_OBSERVER_SHA256 = 'ff8e6d7fdf7b0403ff89665f5c7dbb859b16bdd1bc06a7e27041caa73bfcfa61'
ORIGINAL_ADMISSION_SHA256 = '4e9107350c283f566e7e9f15f747444b2194d001389b005e19d90739839c2994'



# Complete metadata successor of Git blob 8ac8cb06da978720e72bab5517159e95f23d7678.
# Only three declared phase-plan rows changed; all budgets, families and checks
# remain in the independently admitted full metadata for the selected domain.
CURRENT_METADATA_SHA256 = 'e0f6769b8d3771dbaa1712e7d6b197b60edff74a95d1f4509d8725f672f4b2b9'
_METADATA_SUCCESSOR = (
    (b'        "node_count": 8220,\n        "plan_sha256": "0d9a2dce8365a026cec0c6c492174d95882e70b87995e292619915e6b138cf13"',
     b'        "node_count": 8224,\n        "plan_sha256": "cd06dfa80f9c9ff997bff091b99e91a23242d59433fb8bd95e8b36caa9e28ca0"'),
    (b'        "node_count": 504,\n        "plan_sha256": "1234727c5f130d51412fa2eaa7bd83d83fbc004cd1e8f86cf802a0cfedacc115"',
     b'        "node_count": 504,\n        "plan_sha256": "c270d00e9486451cec0dcbddaaf2f9839a1818879537d449cefe82c948841125"'),
    (b'        "node_count": 3394,\n        "plan_sha256": "c4bf8874508ff2e8a6d9da90275912c133693102f6c2fbda7cf7adf76ef9645c"',
     b'        "node_count": 3398,\n        "plan_sha256": "d5c886a93065c30953f1f97632bbb3af456e15857cb369b8e337169015ef6cc7"'),
)


def retained_metadata_bytes(metadata_bytes):
    """Verify both complete fixed profiles and return comparison bytes only."""
    require(type(metadata_bytes) is bytes,
            'SQLite native cold metadata differs from its fixed package profile')
    identity = sha256(metadata_bytes).hexdigest()
    if identity == METADATA_SHA256:
        return metadata_bytes
    require(identity == CURRENT_METADATA_SHA256 and len(metadata_bytes) == 139986,
            'SQLite native cold metadata differs from its fixed package profile')
    retained = metadata_bytes
    for previous, current in _METADATA_SUCCESSOR:
        require(retained.count(current) == 1,
                'SQLite fixed metadata successor is not a unique full-source relation')
        retained = retained.replace(current, previous, 1)
    require(sha256(retained).hexdigest() == METADATA_SHA256,
            'SQLite fixed metadata predecessor differs from the complete original')
    replay = retained
    for previous, current in _METADATA_SUCCESSOR:
        require(replay.count(previous) == 1,
                'SQLite fixed metadata forward source relation is ambiguous')
        replay = replay.replace(previous, current, 1)
    require(replay == metadata_bytes,
            'SQLite fixed metadata complete forward replay differs')
    return retained


def admit_installed_cold(compiler_bytes, cold_bytes, *, contract_bytes,
                         metadata_bytes, authority_bytes):
    """Recheck the original full cold gate against independent package inputs."""
    retained_metadata_bytes(metadata_bytes)
    metadata = read_json(metadata_bytes)
    contract = read_json(contract_bytes)
    authority = read_json(authority_bytes)
    require(type(authority) is dict and set(authority) == {'schema', 'paths'}
            and authority['schema'] == 'hepta.hia.native-source-authority.v1'
            and type(authority['paths']) is list and authority['paths']
            and all(type(name) is str and name and not name.startswith('/')
                    and all(part not in ('', '.', '..') for part in name.split('/'))
                    for name in authority['paths'])
            and authority['paths'] == sorted(set(authority['paths'])),
            'SQLite package has no complete independent native authority')
    require(type(metadata) is dict and type(metadata.get('source_identity')) is dict
            and metadata['source_identity'].get('files') == {}
            and metadata['source_identity'].get('roles', {}).get('authoring_authority')
                == AUTHORITY_SOURCE
            and type(contract) is dict
            and type(contract.get('source_identity')) is dict
            and type(contract['source_identity'].get('files')) is dict,
            'SQLite package native contract has another source domain')
    source_files = contract['source_identity']['files']
    require(CONTRACT_SOURCE not in source_files
            and all(type(name) is str and digest(value)
                    for name, value in source_files.items()),
            'SQLite package native contract has invalid source identities')
    sources = {**source_files, CONTRACT_SOURCE: sha256(contract_bytes).hexdigest()}
    require(set(sources) == set(authority['paths'])
            and sources.get(AUTHORITY_SOURCE) == sha256(authority_bytes).hexdigest()
            and sources.get(METADATA_SOURCE) == sha256(metadata_bytes).hexdigest(),
            'SQLite package native contract omits or changes its complete authority')
    metadata['source_identity']['files'] = source_files
    require(contract == metadata,
            'SQLite package native contract differs from its fixed full metadata')
    return admit_native_report(compiler_bytes, cold_bytes, contract=contract,
                               sources=sources, observer_bytes=reference_image())


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
