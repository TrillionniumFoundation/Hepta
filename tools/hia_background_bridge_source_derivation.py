"""Retain current derivation readers and additionally bind the bridge choice.

This complete-checkout observer is outside the installed, sdist and 1912-source
native authorities. It changes no original reader or historical qualification.
The original current and generation preparation checks execute first. The
additional bridge record must describe the actual unchanged physical files.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_generation_source_derivation as generation
from tools import hia_background_bridge_native_prepare as preparation
from tools import hia_background_bridge_generation_derivation as controls

SELF = 'tools/hia_background_bridge_source_derivation.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
GENERATION_PIN = (19755, '305aff9fe1f1abbbaf818e37ba2be0bbb526eb61ea9e11ce5d3783101bdc05db')
PROFILE = preparation.PROFILE
require = preparation.require


def validate_preparation_selection(report, source):
    source = Path(source)
    require(source == ROOT and (source / SELF).read_bytes() == EXECUTED_SOURCE
            and (source / controls.SELF).read_bytes() == controls.EXECUTED_SOURCE,
            'bridge derivation loaded another physical observer')
    require(controls.ORIGINAL_SOURCES[generation.SELF] == GENERATION_PIN,
            'bridge derivation changed its complete original generation endpoint')
    original = controls.retained_function(generation, 'validate_preparation_selection',
        lambda name: (source / name).read_bytes())
    require(original(report, source) is True,
            'complete original generation preparation checks failed')
    require('background_bridge_successor' in report,
            'actual bridge preparation selection receipt is required')
    preparation.unchanged_retained_generation(source, report['generation_composite_successor'])
    preparation.unchanged(source, report['background_bridge_successor'])
    return True


def product_scope(namespace=None):
    # Select the existing complete function through its documented namespace
    # hook. The original product capture retains every Git, descriptor, before/
    # after inventory, source-mode, physical-identity and terminal check.
    selected = generation.current.current.service.retained_function(
        generation.current, 'product_scope', generation.CURRENT_CAPTURE_PIN,
        {'validate_preparation_selection': validate_preparation_selection})
    return selected(namespace)


def capture_products(source, preparation_path, source_input, expected_head, output):
    return product_scope()['capture'](source, preparation_path, source_input, expected_head, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('validate-preparation', 'capture-products'))
    parser.add_argument('--background-bridge-profile', choices=(PROFILE,), required=True)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--preparation', type=Path, required=True)
    parser.add_argument('--expected-head')
    parser.add_argument('--source-input', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.command == 'validate-preparation':
        report = json.loads((args.preparation / 'report.json').read_bytes())
        require(validate_preparation_selection(report, args.source), 'bridge selection failed')
        print('CURRENT_BRIDGE_PREPARATION_SELECTION_PASS', report['source_count'],
              report['phase_count'], report['qualification_nodes'], flush=True)
    else:
        require(all(value is not None for value in
                    (args.expected_head, args.source_input, args.output)),
                'complete product-capture arguments are required')
        print(json.dumps(capture_products(args.source, args.preparation, args.source_input,
                                         args.expected_head, args.output), sort_keys=True), flush=True)


if __name__ == '__main__':
    main()
