"""Retain typed Git/product observers with a separate current selection.

The original complete functions and their guards execute in private scopes.
The only new callback validates the exact COMMON/operator source selection;
old typed, generation and bridge fields still retain their separate physical
inventories. This observer grants no cold or delivery qualification.
"""
from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_typed_current_source_derivation as previous
from tools import hia_common_operator_native_prepare as preparation
from tools import hia_common_operator_successor as current

SELF = 'tools/hia_common_operator_source_derivation.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
PREVIOUS_PIN = (14366, 'a9926869b36808810f2c10bd75e164735a9e04359794c8635ce555a4feaf21e8')
PROFILE = previous.PROFILE
require, pin, service = current.require, current.pin, current.SERVICE


def checked_previous():
    require(pin(Path(previous.__file__).read_bytes()) == PREVIOUS_PIN,
            'complete typed source/product observer differs')
    require((ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            'COMMON/operator observer differs from its executing source')


def validate_preparation_selection(report, source):
    checked_previous()
    require(previous.validate_preparation_selection(report, source) is True,
            'complete original typed/generation/bridge preparation checks failed')
    require('common_operator_source_successor' in report,
            'actual COMMON/operator preparation record is missing')
    preparation.unchanged(source, report['common_operator_source_successor'])
    return True


def capture(source, expected_head, expected_tree, output, *, authority_profile):
    checked_previous()
    return previous.capture(source, expected_head, expected_tree, output,
                            authority_profile=authority_profile)


def product_scope(namespace=None):
    checked_previous()
    selected = service.retained_function(previous, 'product_scope', PREVIOUS_PIN,
        {'validate_preparation_selection': validate_preparation_selection})
    return selected(namespace)


def capture_products(source, preparation_path, source_input, expected_head, output):
    return product_scope()['capture'](source, preparation_path, source_input, expected_head, output)


def main():
    checked_previous()
    selected = service.retained_function(previous, 'main', PREVIOUS_PIN,
        {'capture': capture, 'capture_products': capture_products})
    return selected()


if __name__ == '__main__':
    main()
