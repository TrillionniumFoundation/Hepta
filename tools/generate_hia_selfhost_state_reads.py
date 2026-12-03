"""Render only the isolated, reversible self-host state-read candidate."""
from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import render_assembly
from tools.hia_selfhost_state_reads import document, metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    doc, _ = document()
    raw = render_assembly(doc).encode()
    path = ROOT / 'examples/hia_bootstrap/selfhost_state_reads.hepta'
    if args.check:
        if path.read_bytes() != raw:
            raise ValueError('checked-in state-read candidate differs from its complete author')
    else:
        path.write_bytes(raw)
    print({'bytes': len(raw), 'sha256': sha256(raw).hexdigest(), 'bounds': metrics(doc),
           'whole_cold_qualified': False})


if __name__ == '__main__':
    main()
