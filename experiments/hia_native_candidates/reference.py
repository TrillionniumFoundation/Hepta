"""Rebuild the historical reference table from the unmodified prior tree."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys


def main(work, cold):
    sys.path.insert(0, str(Path.cwd()))
    from tools.build_hia_json_preflight import build
    module = Path('tools/build_hia_json_preflight.py')
    if sha256(module.read_bytes()).hexdigest() != '7c16e67f36a02df83c620ccc88e541fa6d2f5da815d140b0138e3b1d38c929b7':
        raise ValueError('use the original preflight builder from the reference tree')
    source = ast.parse(module.read_bytes())
    registry, = [ast.literal_eval(i) for i in ast.walk(source) if isinstance(i, ast.Dict) and len(i.keys) > 40]
    if len(registry) != 54:
        raise ValueError('wrong reference coverage')
    record = json.loads(cold.read_bytes())
    compiler = Path(json.loads(Path(record['nested_report']).read_bytes())['generations'][-1]['produced_image'])
    work.mkdir(mode=0o700)
    rows = {}
    for key in sorted(registry):
        source, protocol = registry[key]
        path = build(work / key, compiler, cold, candidate=key)
        item = json.loads(path.read_bytes())
        raw = (path.parent / item['image_path']).read_bytes()
        if sha256(raw).hexdigest() != item['image_sha256']:
            raise ValueError('reference image changed')
        rows[key] = {'source': source, 'protocol': protocol, 'version': item['schema'][-1],
                     'image_sha256': item['image_sha256'], 'image_bytes': len(raw),
                     'manifest_sha256': sha256(path.read_bytes()).hexdigest()}
    result = json.dumps(rows, indent=2) + '\n'
    if result.encode() != Path(__file__).with_name('original.json').read_bytes():
        raise ValueError('reference drift')
    print(result, end='')


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(strict=True))
