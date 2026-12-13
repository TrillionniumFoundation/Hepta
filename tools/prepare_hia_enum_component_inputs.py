"""Build explicit nominal and public HIA component inputs for the enum gate.

The seven roots are compared with this checkout's exact Git objects. This
development command retains every native process receipt and complete source
custody; it grants no original cold, installed or whole-delivery qualification.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import subprocess
import sys

from hepta.hia_nominal_selection import SOURCE_FILES as NOMINAL_SOURCES
from tools.build_hia_nominal_constructor import TRANSPORT_ROLES
from tools.hia_enum_component_inputs import PathBuild, nominal, public
from tools.hia_native_cold_preseed import ROOT_NAMES
from tools.qualify_hia_borrowed_native import Custody, pin

ROOT = Path(__file__).resolve().parents[1]


def prepare(output, roots):
    root = ROOT.resolve(strict=True)
    receipt = Path(roots).resolve(strict=True)
    custody = Custody()
    raw = custody.read(receipt)
    prior = json.loads(raw)
    if [row['name'] for row in prior['bootstrap']] != list(ROOT_NAMES):
        raise ValueError('seven ordered native component roots required')
    head = subprocess.check_output(['git', '--no-replace-objects', '-C', str(root),
                                    'rev-parse', 'HEAD'], timeout=30).decode().strip()
    for row in prior['bootstrap']:
        image = custody.read(row['path'])
        committed = subprocess.check_output(['git', '--no-replace-objects', '-C', str(root),
            'cat-file', 'blob', head + ':native/bootstrap/linux-x86_64/bin/' + row['name']], timeout=30)
        if image != committed or pin(image) != {key: row[key] for key in ('bytes', 'sha256')}:
            raise ValueError('complete native component root differs from this source HEAD')
    for path in (*NOMINAL_SOURCES, *TRANSPORT_ROLES):
        custody.read(root / path)

    def modules():
        for module in tuple(sys.modules.values()):
            filename = getattr(module, '__file__', None)
            if filename is not None:
                path = Path(filename).absolute()
                if path.is_relative_to(root) and path.suffix == '.py':
                    custody.read(path)

    modules()
    builder = PathBuild(root, Path(output).absolute(), receipt, custody)
    try:
        nominal(builder)
        public(builder)
        modules()
        custody.verify()
        current = subprocess.check_output(['git', '--no-replace-objects', '-C', str(root),
                                          'rev-parse', 'HEAD'], timeout=30).decode().strip()
        if current != head:
            raise ValueError('native component source HEAD changed during preparation')
        for path, captured in custody.records.items():
            if path.is_relative_to(root):
                name = path.relative_to(root).as_posix()
                value = pin(captured[0])
                if name in builder.record['sources'] and builder.record['sources'][name] != value:
                    raise ValueError('complete component source capture differs')
                builder.record['sources'][name] = value
        builder.record.update(passed=True, source_head=head, terminal_custody_equal=True,
                              complete_current_source_capture=True, custody=custody.report())
        builder.save()
        return builder.record
    except BaseException as exc:
        builder.record.update(passed=False, error={'type': type(exc).__name__, 'message': str(exc)})
        builder.save()
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--roots', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = prepare(args.output, args.roots)
    print(json.dumps({'passed': result['passed'], 'native_calls': len(result['invocations']),
        'nominal': result['nominal_component']['product'], 'public': result['public_component']['product'],
        'complete_current_source_capture': result['complete_current_source_capture'],
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False}, sort_keys=True))
