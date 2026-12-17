"""Compile v5 transport owners and pin exact source/image/native receipts."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from workspace_v5 import HERE, REPO, SOURCE_ROOT
from native_transport_v5 import ExperimentalImageSelection, ROLES, SELECTION_SCHEMA, role_source
from run_native_admission import PINNED_CLASSIC
from tools.qualify_hia_selfhost import compile_stage


def digest(raw):
    return sha256(raw).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--classic-image', type=Path, required=True)
    parser.add_argument('--object-compilation', type=Path, required=True)
    parser.add_argument('--graph-selection', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve(); output.mkdir(parents=True, exist_ok=False)
    if digest(args.classic_image.read_bytes()) != PINNED_CLASSIC:
        raise ValueError('pinned classic compiler image required')
    sources = {role: role_source(role).read_bytes() for role in ROLES}
    for role in ('frontend', 'linker'):
        stem, case, _factory = ROLES[role]
        if sources[role] != (HERE / (stem + '.hepta')).read_bytes():
            raise ValueError('generated and shipped source differ')
        compile_stage(output, case, args.classic_image, sources[role])
    graph = json.loads(args.graph_selection.read_bytes())
    selections = {}
    for role in (*ROLES, 'graph'):
        if role == 'graph':
            image, receipt = Path(graph['image_path']), Path(graph['receipt_path'])
            source_sha = digest(role_source(role).read_bytes())
        else:
            stem, case, _factory = ROLES[role]
            directory = args.object_compilation.resolve() if role == 'object' else output
            image, receipt = directory / (case + '.image.bin'), directory / (case + '.receipt.json')
            source_sha = digest(sources[role])
        value = {'schema': SELECTION_SCHEMA, 'role': role, 'source_sha256': source_sha,
                 'compiler_sha256': PINNED_CLASSIC, 'image_path': str(image),
                 'image_sha256': digest(image.read_bytes()), 'receipt_path': str(receipt),
                 'receipt_sha256': digest(receipt.read_bytes()), 'release_qualified': False}
        path = output / (role + '.selection.json')
        raw = (json.dumps(value, indent=2, sort_keys=True) + '\n').encode(); path.write_bytes(raw)
        selected = ExperimentalImageSelection(role, str(path), digest(raw)); selected.check()
        selections[role] = {'path': str(path), 'sha256': digest(raw)}
    report = {'schema': 'hepta.audit.compiler-v5-native-selections.v1', 'selections': selections,
              'native_compiler_calls_this_invocation': 2, 'prior_native_object_compiler_call': 1,
              'graph_compilation_reused': True, 'full_cold_qualification_passed': False,
              'production_activated': False}
    (output / 'selections.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'status': 'V5_NATIVE_SOURCE_IMAGE_RECEIPT_BINDINGS_PASS', 'roles': list(selections)}))


if __name__ == '__main__':
    main()
