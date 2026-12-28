"""Compare default hosted and v3-selected products using the same admitted cold evidence."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path.cwd()))
from tools import build_hia_cli_native as cli, build_hia_machine_encoding as encoder
from tools import build_hia_release_install as install, build_hia_release_selection as selection


def main(work):
    cold = work / 'cold1.json'
    nested = json.loads(Path(json.loads(cold.read_bytes())['nested_report']).read_bytes())
    compiler = Path(nested['generations'][-1]['produced_image'])
    outputs = {}
    with TemporaryDirectory(prefix='ordinary-', dir=work) as folder:
        for name, module, product, roles in (
                ('cli_native', cli, 'manifest.json', 2),
                ('machine_encoding', encoder, 'manifest.json', 1),
                ('release_install', install, 'hia-release', 3),
                ('release_selection', selection, 'hia-select', 4)):
            reference = Path(folder) / name
            selected = work / name
            result = module.build(reference, compiler, cold)
            if result != reference / product or (reference / 'native-source-builder').exists():
                raise ValueError('unexpected reference route ' + name)
            files = [p.relative_to(selected) for p in selected.rglob('*.image.bin')]
            if len(files) != roles:
                raise ValueError('role count differs ' + name)
            files.append(Path(product))
            if module is cli:
                files.extend((Path('control/manifest.json'), Path('format/manifest.json')))
            for rel in files:
                raw = (reference / rel).read_bytes()
                if not raw or raw != (selected / rel).read_bytes():
                    raise ValueError('reference differs ' + str(rel))
                outputs[str(Path(name) / rel)] = sha256(raw).hexdigest()
    print(json.dumps({'schema': 'hepta.hia.runtime-manifest-defaults.v1', 'status': 'PASS',
                      'cold_report_sha256': sha256(cold.read_bytes()).hexdigest(),
                      'identical_files': outputs}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
