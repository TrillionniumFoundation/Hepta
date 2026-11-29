"""Retain the D5 source-data assertion under bare original unittest discovery."""
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import tempfile

from tools import hia_native_cold_caller_history as cold
from tools import hia_publication_stream_source_history as current

SOURCE = 'tests/hia_artifact_delivery_source_fixture.py'
CONTROL = 'test_original_complete_63_ids_bodies_and_public_policy_are_preserved'
FIXTURE = 'tests/fixtures/hia_artifact_delivery_original_5da589f0.json'
FIXTURE_SHA256 = '3b6fb4c69e5923d0483b01bd368525d1e7a71575865a9913c69705001f009a42'
AUTHOR = 'tools/generate_hia_artifact_publication.py'
OLD_AUTHOR = 'tests/fixtures/hia_artifact_delivery_generator_5da589f0.py.txt'
OLD_AUTHOR_SHA256 = '80f66021e7b3fdb97360bab5d2624561822937d3952a4d36972a17ffdffcf56b'
CALLERS = ('tests/test_artifact_publication.py',
           'tests/test_hia_artifact_publication_native.py',
           'tests/test_hia_artifact_publication_route.py',
           'tests/test_hia_agent_artifact_store_native.py')
ROUTE = CALLERS[2]
ROUTE_CURRENT = (14742, '32026b1a35fd73feb127c5940025bde37312948894b68615d5452317203c7d49')
ARTIFACT_READER = 'tools/hia_artifact_caller_source_history.py'
ARTIFACT_READER_PIN = (12141, '13faf26a77ad26be57648644d4a8507ad2ba7ec5044db7939e7687a9af6ba8c4')
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()


@contextmanager
def source_view(root, *, take=Path.read_bytes):
    snapshot = current.Snapshot(root, take)
    if (snapshot.read(SOURCE) != _EXECUTED_SOURCE
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError('D5 source fixture executing module differs from its root')
    entry = snapshot.read(current.ENTRY)
    if current.pin(entry) != current.CURRENT[current.ENTRY]:
        raise ValueError('D5 source fixture requires the exact registered class entry')
    current.predecessor(current.ENTRY, entry)
    frozen = snapshot.read(FIXTURE)
    if sha256(frozen).hexdigest() != FIXTURE_SHA256:
        raise ValueError('D5 original complete source authority changed')
    authority = json.loads(frozen)
    if authority['direct_caller_modules'] != list(CALLERS):
        raise ValueError('D5 original four-caller source domain changed')
    physical = {name: snapshot.read(name) for name in CALLERS}
    prior, history = cold.prepare(snapshot.root, physical,
        take=lambda path: snapshot.read(Path(path).relative_to(snapshot.root).as_posix()))
    artifact_path = None
    if current.pin(physical[ROUTE]) == ROUTE_CURRENT:
        reader_raw = snapshot.read(ARTIFACT_READER)
        if current.pin(reader_raw) != ARTIFACT_READER_PIN:
            raise ValueError('D5 exact route successor reader changed')
        from tools import hia_artifact_caller_source_history as artifact
        artifact_path = Path(artifact.__file__).resolve(strict=True)
        if artifact_path.read_bytes() != reader_raw:
            raise ValueError('D5 route successor executing reader differs')
        # This already-reviewed later route uses the same full original file;
        # the cold caller relation remains unchanged for its own current pair.
        prior[ROUTE], proof = artifact.reviewed(snapshot.root, ROUTE, physical[ROUTE],
            take=lambda path: snapshot.read(Path(path).relative_to(snapshot.root).as_posix()))
        if proof is None or proof.get('strict_cold_compiler_selection_only') is not True:
            raise ValueError('D5 exact route successor proof is absent')
    for name, raw in prior.items():
        expected = authority['source_files'][name]
        if current.pin(raw) != (expected['bytes'], expected['sha256']):
            raise ValueError('D5 caller is outside its original complete domain: ' + name)
    old_author = snapshot.read(OLD_AUTHOR)
    if sha256(old_author).hexdigest() != OLD_AUTHOR_SHA256:
        raise ValueError('D5 original publication policy authority changed')
    files = {**prior, FIXTURE: frozen, OLD_AUTHOR: old_author,
             AUTHOR: snapshot.read(AUTHOR)}
    with tempfile.TemporaryDirectory(prefix='hia-original-d5-source-') as directory:
        destination = Path(directory)
        expected = {}
        for name, raw in files.items():
            path = destination / name; path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            mode = snapshot._initial[name][1]; path.chmod(mode)
            expected[name] = raw, mode
        cold.verify_unchanged(history)
        snapshot.verify()
        try:
            yield destination
        finally:
            # The unchanged TestCase and all of its original cleanups have
            # finished before this final complete current/old source readback.
            cold.verify_unchanged(history)
            snapshot.verify()
            if _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE:
                raise ValueError('D5 source fixture changed during its original assertion')
            if artifact_path is not None and artifact_path.read_bytes() != snapshot.captured[ARTIFACT_READER]:
                raise ValueError('D5 route successor executing reader changed at terminal')
            for name, row in expected.items():
                if current.physical(destination, name) != row:
                    raise ValueError('D5 original data view changed: ' + name)


def install(test_class, namespace):
    original = test_class.setUp
    if getattr(original, '_hia_original_d5_source', False):
        raise ValueError('D5 source fixture was installed twice')

    def setUp(self):
        if self._testMethodName != CONTROL:
            return original(self)
        before = namespace['ROOT']
        context = source_view(before)
        view = context.__enter__()
        namespace['ROOT'] = view

        def terminal():
            changed = namespace.get('ROOT') != view
            namespace['ROOT'] = before
            context.__exit__(None, None, None)
            if changed:
                raise ValueError('D5 source test root changed during its original assertion')

        # Register first so all cleanups added by the original setUp and test
        # execute before the last physical readback and root restoration.
        self.addCleanup(terminal)
        return original(self)

    setUp._hia_original_d5_source = True
    test_class.setUp = setUp
