"""Check added assembler fixtures against the same stock and fused command pins."""
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from corpus import asm, authoring, digest, require


def compare(root, stock, fused):
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD']).decode().strip()
    before = (digest(stock.read_bytes()), digest(fused.read_bytes()))
    require(before == ('763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60',
                       '9a30762e5d68da1394f36a8168df5eccfe21c99413d971ea38b131bc6d918e59'),
            'unexpected compilers')
    rows = []
    with tempfile.TemporaryDirectory() as work:
        def call(program, raw):
            result = subprocess.run([program], input=raw, cwd=work, capture_output=True,
                                    env={'PATH': ''}, check=True, timeout=30)
            require(not result.stderr and result.stdout, 'unclean output')
            return result.stdout
        for name in ('assembler.hepta', 'toggle.hepta'):
            path = root / name
            raw = path.read_bytes()
            core = asm.assemble_program(raw)
            v1, v2, _ = authoring(core, asm)
            reference = call(stock, v1.encode())
            require(call(fused, raw) == call(fused, v2.encode()) == reference
                    and path.read_bytes() == raw, 'increment or output changed')
            rows.append(dict(name=name, source_sha256=digest(raw), core_sha256=core.sha256,
                             size=len(reference), product_sha256=digest(reference)))
    require(before == (digest(stock.read_bytes()), digest(fused.read_bytes()))
            and head == subprocess.check_output(['git', 'rev-parse', 'HEAD']).decode().strip()
            and not subprocess.check_output(['git', 'status', '--porcelain'],
                                            env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0'}), 'source changed')
    return dict(parser_head=head, stock_sha256=before[0], fused_sha256=before[1], added=rows,
                outputs_executed=False, driver_sha256=digest(Path(__file__).read_bytes()))


if __name__ == '__main__':
    print(json.dumps(compare(*(Path(p).resolve(strict=True) for p in sys.argv[1:])), indent=2, sort_keys=True))
