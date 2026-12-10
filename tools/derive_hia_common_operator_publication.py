"""Derive the COMMON/operator/workspace generation through the full typed chain.

Preparation retains the complete original four-stage native production and
its pending-source evidence. Derivation retains all nine original stages and
requires an independently reviewed matching manifest/contract commit. The
seven roots, sixty phases, original limits, thirteen products, two frontend
constructions, portable inverse and all physical custody checks remain intact.
No old A/B qualification is transferred to this source generation.
"""
from __future__ import annotations

import ast
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import derive_hia_typed_current_publication as previous
from tools import hia_common_operator_successor as current
from tools import hia_common_operator_source_derivation as selected
from tools import export_hia_common_operator_bootstrap as export

SELF = 'tools/derive_hia_common_operator_publication.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
PREVIOUS_PIN = (33155, '7e2ac37b4c8e0358fb5734e6853b6525afeac83fb90852ab1c9baed83fa68374')
TYPED_PREDECESSOR_PIN = (33032, 'f776a7b4213f08b69a19f93a0e4fd797cf370188ad86c7efadeac3234da6d44e')
AUTHORING_SELECTION = (
    b"        ('tools/author_hia_native_distribution_frontend.py', "
    b"'tools/author_hia_typed_native_distribution_frontend.py', 1),\n")
SCHEMA = 'hepta.hia.common-operator-publication-observation.v1'
require, pin, service = current.require, current.pin, current.SERVICE


def typed_predecessor(raw):
    """Recover the entire prior observer from one exact author selection."""
    require(type(raw) is bytes and pin(raw) == PREVIOUS_PIN
            and raw.count(AUTHORING_SELECTION) == 1,
            'complete current typed publication observer differs')
    retained = raw.replace(AUTHORING_SELECTION, b'')
    require(pin(retained) == TYPED_PREDECESSOR_PIN,
            'complete original typed publication inverse differs')
    anchor = b"        ('tools/hia_background_bridge_native_prepare.py', selected.preparation.SELF, 1),\n"
    require(retained.count(anchor) == 1
            and retained.replace(anchor, anchor + AUTHORING_SELECTION) == raw,
            'complete typed publication forward replay differs')
    return retained


def checked_previous():
    raw = Path(previous.__file__).read_bytes()
    typed_predecessor(raw)
    require(raw == previous.EXECUTED_SOURCE,
            'complete original typed publication observer differs')
    require((ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            'COMMON/operator publication observer differs from its executing source')
    return raw


def retained_initializer():
    checked_previous()
    return service.retained_function(previous, 'retained_initializer', PREVIOUS_PIN,
        {'SELF': SELF, 'EXECUTED_SOURCE': EXECUTED_SOURCE, 'SCHEMA': SCHEMA,
         'selected': selected})()


def retained_preparation_reader(manifest_pin, contract_pin):
    checked_previous()
    return service.retained_function(previous, 'retained_preparation_reader', PREVIOUS_PIN,
        {'selected': selected})(manifest_pin, contract_pin)


def observation_classes():
    raw = checked_previous()
    classes = [node for node in ast.parse(raw).body
               if isinstance(node, ast.ClassDef) and node.name in ('Observation', 'CommittedObservation')]
    require([node.name for node in classes] == ['Observation', 'CommittedObservation'],
            'complete original typed observation class inventory differs')
    scope = dict(vars(previous), SELF=SELF, EXECUTED_SOURCE=EXECUTED_SOURCE,
        SCHEMA=SCHEMA, selected=selected, export=export,
        retained_initializer=retained_initializer,
        retained_preparation_reader=retained_preparation_reader)
    exec(compile(ast.Module(body=classes, type_ignores=[]),
                 '<common-operator-complete-observation-classes>', 'exec'), scope)
    return scope['Observation'], scope['CommittedObservation']


def preparation_program():
    raw = checked_previous()
    nodes = [node for node in ast.parse(raw).body if isinstance(node, ast.FunctionDef) and node.name == 'prepare']
    require(len(nodes) == 1, 'complete original pending preparation entry differs')
    before = (
        "run('preparation', selected.preparation.SELF, "
        "[*common, '--base', expected_head, '--preseed', output / 'preseed', "
        "'--output', output / 'preparation', '--frontend-vm-profile', retained.BORROWED_PROFILE, "
        "'--native-source-profile', typed.PROFILE, '--generation-composite-profile', retained.GENERATION_PROFILE, "
        "'--background-bridge-profile', selected.preparation.bridge.PROFILE])")
    after = before[:-2] + ", '--common-operator-profile', " + repr(current.PROFILE) + '])'
    return previous.selected.previous._statement_successor(
        ast.Module(body=nodes, type_ignores=[]), before, after)


def derivation_program():
    checked_previous()
    original = previous.derivation_program()
    selected_tree = service.replace_constants(original, (
        ('tools/hia_typed_current_source_derivation.py', selected.SELF, 1),
        ('tools/hia_typed_current_native_prepare.py', selected.preparation.SELF, 1),
        ('tools/export_hia_borrowed_u64_bootstrap.py', export.SELF, 1),
        ('TYPED_CURRENT_THIRTEEN_PRODUCTS_PASS', 'COMMON_OPERATOR_THIRTEEN_PRODUCTS_PASS', 1)))
    before = (
        "run('preparation', 'tools/hia_common_operator_native_prepare.py', "
        "[*common, '--base', args.expected_head, '--preseed', output / 'preseed', "
        "'--output', output / 'preparation', '--frontend-vm-profile', BORROWED_PROFILE, "
        "'--native-source-profile', AUTHORITY_PROFILE, '--generation-composite-profile', GENERATION_PROFILE, "
        "'--background-bridge-profile', selected.preparation.bridge.PROFILE])")
    after = before[:-2] + ", '--common-operator-profile', " + repr(current.PROFILE) + '])'
    return previous.selected.previous._statement_successor(selected_tree, before, after)


def prepare(source, expected_head, output, root_git_source):
    observation, committed = observation_classes()
    scope = dict(vars(previous), SELF=SELF, EXECUTED_SOURCE=EXECUTED_SOURCE,
        SCHEMA=SCHEMA, selected=selected, export=export, Observation=observation,
        CommittedObservation=committed)
    exec(compile(ast.fix_missing_locations(preparation_program()),
                 '<common-operator-complete-pending-preparation>', 'exec'), scope)
    return scope['prepare'](source, expected_head, output, root_git_source)


def derivation_function(manifest_pin, contract_pin):
    checked_previous()
    observation, committed = observation_classes()
    selected_function = service.retained_function(previous, 'derivation_function', PREVIOUS_PIN,
        {'SELF': SELF, 'EXECUTED_SOURCE': EXECUTED_SOURCE, 'selected': selected,
         'Observation': observation, 'CommittedObservation': committed,
         'derivation_program': derivation_program})
    return selected_function(manifest_pin, contract_pin)


def main():
    checked_previous()
    selected_main = service.retained_function(previous, 'main', PREVIOUS_PIN,
        {'SELF': SELF, 'EXECUTED_SOURCE': EXECUTED_SOURCE,
         'prepare': prepare, 'derivation_function': derivation_function})
    return selected_main()


if __name__ == '__main__':
    main()
