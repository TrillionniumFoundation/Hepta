"""Regenerate the three tracked current Worker installation inputs.

The original binder and installed-entry authors remain the only constructors.
The identity pair, manifest, continuation frontend, and installation recipes
depend on an explicit installation context and are not outputs of this entry.
No generated machine code, native Worker, or installer executes here.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_installed_worker_entry as entry
from tools import generate_hia_worker_install_bind as binder
from tools.hia_release_source_plan import write_author_output

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = 'hepta.hia.current-worker-install-source-author.v1'
OUTPUTS = (
    'examples/hia_bootstrap/source_worker_install_bind.hepta',
    entry.SOURCE,
    entry.PACKER,
)
MAX_SOURCE_BYTES = 1 << 20


def checked_outputs(values):
    if type(values) is not dict or tuple(values) != OUTPUTS:
        raise ValueError('complete ordered current installation source domain required')
    for name, raw in values.items():
        if type(raw) is not bytes or not 0 < len(raw) <= MAX_SOURCE_BYTES:
            raise ValueError('complete bounded installation source required: ' + name)
    return values


def outputs():
    # The retained entry packer reads its assembly adapter relative to cwd.
    # Bind that interpretation to this complete source, never to ambient files.
    if Path.cwd().resolve(strict=True) != ROOT:
        raise ValueError('current installation authors require their exact source root')
    binding, _ = binder.render('03')
    return checked_outputs({
        OUTPUTS[0]: binding.encode(),
        OUTPUTS[1]: render_assembly(entry.source_document()).encode(),
        OUTPUTS[2]: render_assembly(entry.packer_document()).encode(),
    })


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    values = checked_outputs(outputs())
    for name, raw in values.items():
        write_author_output(ROOT / name, raw, checking=args.check)
    print(json.dumps({
        'schema': SCHEMA, 'mode': 'check' if args.check else 'write',
        'outputs': {name: {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
                    for name, raw in values.items()},
        'native_execution_qualified': False, 'installation_qualified': False,
        'release_qualified': False,
    }, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
