"""An explicit four-caller source inventory view for the unchanged Artifact63 guard.

The complete current inputs stay physical. This scope only checks retained
method inventory and public policy source; it never qualifies product execution.
"""
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import stat

SELF = 'tools/hia_artifact_inventory_source_history.py'
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()
FIXTURE = 'tests/fixtures/hia_artifact_delivery_original_5da589f0.json'
FIXTURE_PIN = {'bytes': 21744, 'sha256': '3b6fb4c69e5923d0483b01bd368525d1e7a71575865a9913c69705001f009a42'}
CONTROL = 'tests/test_hia_artifact_delivery.py'
CONTROL_PIN = {'bytes': 13064, 'sha256': '11865a8a64addd4a4bbc71674572945f7150ea6d9274209489f30f5fc65d4cba'}
DIRECT = (
    'tests/test_artifact_publication.py',
    'tests/test_hia_artifact_publication_native.py',
    'tests/test_hia_artifact_publication_route.py',
    'tests/test_hia_agent_artifact_store_native.py',
)
CURRENT = {
    DIRECT[0]: {'bytes': 9254, 'sha256': '79c787f56afc52c06846dd48f151a90aa4c496c38c5c22752158061f9bc4e24f'},
    DIRECT[1]: {'bytes': 19607, 'sha256': 'de92f2dc85c187fb0834de801899801c6cb1c36ab03909dab07554bcf15ee0dc'},
    DIRECT[2]: {'bytes': 14742, 'sha256': '32026b1a35fd73feb127c5940025bde37312948894b68615d5452317203c7d49'},
    DIRECT[3]: {'bytes': 20310, 'sha256': 'be55df8b173a6ca1af4072426ef5dedf739867d9251ac0f1462e266718defe9d'},
}
PRIOR = {
    **CURRENT,
    DIRECT[1]: {'bytes': 19670, 'sha256': '0e0b139387f69152c54b7d5f4f4533a87bfcd539552badb613c1bef60dc3ed2a'},
    DIRECT[2]: {'bytes': 14759, 'sha256': '55b8c074a57a58e66ea561a89f930f0302f877182f9597f67d7db40b1425d765'},
}
ROUTE_BEFORE = (
    b"                outer=json.loads(Path(cold_path).read_bytes());inner=json.loads(Path(outer['nested_report']).read_bytes())\n"
    b"                app=build(root/'build',Path(inner['generations'][-1]['produced_image']),Path(cold_path))\n"
)
ROUTE_AFTER = (
    b"                from tools.hia_cold_compiler import compiler_from_cold_report\n"
    b"                compiler=compiler_from_cold_report(Path(cold_path))\n"
    b"                app=build(root/'build',compiler,Path(cold_path))\n"
)
ROUTE_RELATION = {
    'old_bytes': PRIOR[DIRECT[2]]['bytes'], 'old_sha256': PRIOR[DIRECT[2]]['sha256'],
    'new_bytes': CURRENT[DIRECT[2]]['bytes'], 'new_sha256': CURRENT[DIRECT[2]]['sha256'],
    'hunks': [{'old_offset': 11386, 'new_offset': 11386,
               'old_hex': ROUTE_BEFORE.hex(), 'new_hex': ROUTE_AFTER.hex()}],
}
REQUIRED = (SELF, FIXTURE, CONTROL, *DIRECT,
            'tools/generate_hia_artifact_publication.py',
            'tests/fixtures/hia_artifact_delivery_generator_5da589f0.py.txt')
SCOPE = 'EXPLICIT_ORIGINAL_ARTIFACT_DIRECT_CALLER_INVENTORY_ONLY'


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('Artifact inventory requires immutable source bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def route_predecessor(raw):
    """Recover the fixed complete old route and independently replay its update."""
    from tools import hia_frozen_component_sources as engine
    if pin(raw) != CURRENT[DIRECT[2]]:
        raise ValueError('Artifact inventory complete physical route differs')
    prior = engine.history_inverse(raw, ROUTE_RELATION, PRIOR[DIRECT[2]])
    if (prior.count(ROUTE_BEFORE) != 1 or raw.count(ROUTE_AFTER) != 1
            or prior.replace(ROUTE_BEFORE, ROUTE_AFTER, 1) != raw):
        raise ValueError('Artifact inventory complete route forward replay differs')
    return prior


def prepare(history, names):
    """Bind the executing readers, fixed authority, and all four physical callers."""
    from tools import hia_native_cold_caller_history as cold
    root = history.root
    if not set(REQUIRED) <= set(names):
        raise ValueError('Artifact inventory omitted a complete source input')
    if (history.capture(root / SELF) != _EXECUTED_SOURCE
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError('Artifact inventory executing reader differs')
    frozen = history.capture(root / FIXTURE)
    if pin(frozen) != FIXTURE_PIN:
        raise ValueError('Artifact inventory fixed original authority differs')
    authority = json.loads(frozen)
    if (authority['schema'] != 'hepta.hia.artifact-delivery-original.v1'
            or authority['base_commit'] != '5da589f0bf6444c2c0acd95e2ba778c7e4ae1cfd'
            or authority['direct_caller_modules'] != list(DIRECT)
            or authority['declared_original_test_count'] != 63
            or len(authority['declared_original_test_ids']) != 63
            or len(set(authority['declared_original_test_ids'])) != 63):
        raise ValueError('Artifact inventory original four-module/63-method scope differs')
    if pin(history.capture(root / CONTROL)) != CONTROL_PIN:
        raise ValueError('Artifact inventory complete original control module differs')
    reader = history.capture(root / cold.HISTORY_SOURCE)
    if (pin(reader) != {'bytes': 44659, 'sha256': '0beac4d7b6f9ca0f87aa7b8f6b63cf2ec0a234228e7358d8ff0f33f8e78ee6e1'}
            or Path(cold.__file__).read_bytes() != reader):
        raise ValueError('Artifact inventory native cold reader differs')
    actual = {name: history.capture(root / name) for name in DIRECT}
    if {name: pin(raw) for name, raw in actual.items()} != CURRENT:
        raise ValueError('Artifact inventory physical caller group is mixed or unknown')
    projected, held = cold.prepare(root, actual, take=history.capture)
    if held is None:
        raise ValueError('Artifact inventory lost its physical cold source relation')
    projected[DIRECT[2]] = route_predecessor(actual[DIRECT[2]])
    for name, raw in projected.items():
        old = {key: authority['source_files'][name][key] for key in ('bytes', 'sha256')}
        if pin(raw) != old or old != PRIOR[name]:
            raise ValueError('Artifact inventory complete original caller differs: ' + name)
    proof = {
        'schema': 'hepta.hia.artifact-inventory-source-history.v1', 'scope': SCOPE,
        'authority': {'path': FIXTURE, **FIXTURE_PIN},
        'original_commit': authority['base_commit'],
        'reviewed_current_commit': 'de773e5530e170a9121036b0423c94197842acc6',
        'direct_caller_modules': list(DIRECT),
        'declared_original_test_ids': list(authority['declared_original_test_ids']),
        'complete_current_sources': {n: pin(r) for n, r in actual.items()},
        'complete_retained_sources': {n: pin(r) for n, r in projected.items()},
        'native_cold_source_history': held['review'],
        'route_exact_relation': ROUTE_RELATION,
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False,
        'current_product_execution_qualified': False,
        'whole_native_stack_qualified': False,
    }
    cold.verify_unchanged(held)
    return projected, held, proof


@contextmanager
def original_source_view(root, destination, names, *, take=Path.read_bytes):
    from tools import hia_current_source_generation as current
    from tools import hia_native_cold_caller_history as cold
    if (not isinstance(names, (list, tuple)) or any(type(n) is not str for n in names)
            or len(set(names)) != len(names)):
        raise ValueError('Artifact inventory source names are not complete unique strings')
    _, history = current.prepare(root, take=take, project_reader=True)
    projected, held, proof = prepare(history, names)
    destination = Path(destination).absolute()
    destination.mkdir(mode=0o700, exist_ok=False)
    expected = {}
    for name in names:
        actual = history.capture(history.root / name)
        raw = projected.get(name, actual)
        mode = history._initial[name][1]
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
        path.chmod(mode)
        expected[name] = (raw, mode)
    cold.verify_unchanged(held)
    current.verify_unchanged(history)
    current._terminal_physical(history)
    captured = tuple(sorted(history._initial.items()))
    record = history.review()
    record.update(scope=SCOPE, historical_view=str(destination),
                  artifact_inventory_source_history=proof,
                  historical_sources={n: {**pin(raw), 'mode': mode}
                                      for n, (raw, mode) in expected.items()},
                  materialized_projection_paths=list(DIRECT),
                  terminal_reread_identical=False)
    before = json.dumps(record, sort_keys=True)
    try:
        yield destination, record, history
    finally:
        cold.verify_unchanged(held)
        current.verify_unchanged(history)
        # Finish callbacks before an independent physical read of every captured
        # byte and mode, including inputs outside the four projected callers.
        current._terminal_physical(history)
        if tuple(sorted(history._initial.items())) != captured:
            raise ValueError('Artifact inventory complete physical capture changed')
        if json.dumps(record, sort_keys=True) != before:
            raise ValueError('Artifact inventory source review changed')
        if _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE:
            raise ValueError('Artifact inventory executing reader changed')
        for name, (raw, mode) in expected.items():
            path = destination / name
            info = path.lstat()
            if (not stat.S_ISREG(info.st_mode) or path.is_symlink() or info.st_nlink != 1
                    or path.read_bytes() != raw or stat.S_IMODE(info.st_mode) != mode):
                raise ValueError('Artifact inventory retained source changed: ' + name)
        record['actual_after'] = history.review()['complete_physical_sources']
        record['terminal_reread_identical'] = True
