"""Select the existing publication executable inside a private ledger build only."""
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from hepta import artifact_publication
from tools import build_hia_artifact_publication as publication, build_hia_installed_release_ledger as ledger
from tools import qualify_hia_selfhost
from tools.hia_installed_release_build import IMAGE


def need(test, message):
    if not test:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def main(work):
    cold = work / 'cold1.json'
    nested = json.loads(Path(json.loads(cold.read_bytes())['nested_report']).read_bytes())
    compiler = Path(nested['generations'][-1]['produced_image'])
    record = work / 'builder/build.json'
    options = {'source_builder_manifest': record, 'source_builder_manifest_sha256': digest(record)}
    directory = work / 'publisher-check'
    directory.mkdir(mode=0o700)
    executable = publication.build(directory / 'ordinary-publisher', compiler, cold)
    identity = digest(executable)
    owner = executable.parent / 'build.json'
    baseline = digest(owner)
    events = []

    def hook(event, args):
        if event != 'subprocess.Popen':
            return
        path, argv, _, env = args
        need(path.startswith('/proc/self/fd/') and env == {'PATH': ''}, 'unexpected child')
        fd = int(path.rsplit('/', 1)[1])
        need(fcntl.fcntl(fd, getattr(fcntl, 'F_GET_SEALS', 1034)) & 15 == 15, 'missing seals')
        if digest(Path(path)) == identity:
            need(len(argv) == 4 and Path(argv[3]).parent == output, 'wrong publication destination')
            events.append((argv[1], Path(argv[3]).name))

    sys.addaudithook(hook)
    ordered = [IMAGE, 'build.json', 'manifest.json']
    normal = [(operation, name) for operation in ('publish', 'verify') for name in ordered]
    publish = artifact_publication.publish_verified

    def replace(stage, target, raw):
        value = publish(stage, target, raw)
        if target.name == 'manifest.json':
            target.unlink()
            target.write_bytes(b'competitor')
        return value

    with patch.dict(os.environ, {'HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST': str(owner)}), \
            patch.object(qualify_hia_selfhost, 'compile_stage', side_effect=AssertionError('fallback')):
        output = directory / 'positive'
        ledger.build(output, compiler, cold, **options)
        need(events == normal, 'publisher operation order')
        for name in ordered:
            need((output / name).read_bytes() == (work / 'selected' / name).read_bytes(), 'artifact drift')
        output = directory / 'race'
        with patch.object(artifact_publication, 'publish_verified', side_effect=replace):
            try:
                ledger.build(output, compiler, cold, **options)
            except artifact_publication.PublicationRejected:
                pass
            else:
                raise ValueError('replacement was accepted')
        need(events == normal + normal + [('withdraw', name) for name in reversed(ordered)]
             and (output / 'manifest.json').read_bytes() == b'competitor'
             and not any((output / name).exists() for name in ordered[:2]), 'unsafe withdrawal')
    need(digest(owner) == baseline and digest(executable) == identity, 'changed publisher')
    print(json.dumps({'schema': 'hepta.hia.ledger-native-publication-comparison.v1', 'status': 'PASS',
                      'publisher_sha256': identity, 'publisher_construction_hosted': True,
                      'positive_operations': events[:6], 'race_operations': events[6:],
                      'competing_manifest_preserved': True, 'own_links_withdrawn': True,
                      'default_changed': False, 'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
