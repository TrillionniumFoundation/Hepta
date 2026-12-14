"""Build the explicit borrowed resource module profile; never execute its ELF."""
from __future__ import annotations
import argparse
from pathlib import Path
from hepta.hia_borrowed_modules import build_borrowed_workspace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--entry', required=True)
    for role in ('graph', 'object', 'linker', 'frontend'):
        parser.add_argument('--' + role + '-manifest', type=Path, required=True)
        parser.add_argument('--' + role + '-manifest-sha256', required=True)
    args = parser.parse_args()
    with args.source.open('rb') as stream:
        raw = stream.read((8 << 20) + 1)
    # The fixed selection boundary requires explicit text, never a Path object.
    options = {role + '_manifest': str(getattr(args, role + '_manifest'))
               for role in ('graph', 'object', 'linker', 'frontend')}
    options.update({role + '_manifest_sha256': getattr(args, role + '_manifest_sha256')
                    for role in ('graph', 'object', 'linker', 'frontend')})
    print(build_borrowed_workspace(raw, args.output, entry=args.entry, **options))


if __name__ == '__main__':
    main()
