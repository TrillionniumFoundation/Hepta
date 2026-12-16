"""Build the three current Core components through the normal sealed source builder.

The selected compiler and complete cold receipt must match the current source
contract. This entry only produces flat component images and their manifests;
it does not link, invoke, install or activate the resulting compiler.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from tools.hia_current_core_component_custody import build_current_components


CANDIDATES = (
    'current-budgeted-core-frontend',
    'current-budgeted-core-object',
    'current-budgeted-core-linker',
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--cold-report', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    manifests, production_record = build_current_components(
        args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve())
    print(json.dumps({'schema': 'hepta.hia.current-budgeted-core-components.v1',
                      'manifests': {role: str(manifests[role]) for role in CANDIDATES},
                      'production_record': str(production_record),
                      'produced_component_images_invoked': False,
                      'target_compiler_constructed': False,
                      'default_provider_activated': False}, sort_keys=True))


if __name__ == '__main__':
    main()
