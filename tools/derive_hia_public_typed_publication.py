"""Derive one complete public/typed generation through the original native gates.

The original four-stage native producer and nine-stage committed derivation
retain all source, descriptor, process, deadline and product assertions.
Exact explicit source-domain selections have complete AST inverses. A fresh
producer commit and fresh full cold/install qualification remain mandatory.
"""
from __future__ import annotations
import ast
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import derive_hia_common_operator_publication as previous
from tools import derive_hia_typed_current_publication as typed
from tools import hia_public_typed_source_profile as current
from tools import hia_public_typed_source_derivation as selected
from tools import hia_public_typed_source_history as history
from tools import export_hia_public_typed_bootstrap as export

SELF = 'tools/derive_hia_public_typed_publication.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
PREVIOUS_PIN = (7424, '2d364c7c1ba1aeee8b087a5cce17e95d08443520a3860cd632e6bae6671527ec')
TYPED_PIN = (33155, '7e2ac37b4c8e0358fb5734e6853b6525afeac83fb90852ab1c9baed83fa68374')
SCHEMA = 'hepta.hia.public-typed-publication-observation.v1'
FRONTEND_AUTHOR = 'tools/author_hia_public_typed_native_distribution_frontend.py'
SUPPORT = (current.SELF, selected.preparation.SELF, selected.SELF,
    history.SELF, history.AUTHOR, history.PROFILE, SELF, export.SELF,
    FRONTEND_AUTHOR, 'tests/test_hia_public_typed_source_profile.py')
service = current.SERVICE
need, pin, encoded, original = typed.need, typed.pin, typed.encoded, typed.original


def checked_previous():
    current.checked_previous()
    need(current.pin(Path(previous.__file__).read_bytes()) == PREVIOUS_PIN
         and current.pin(Path(typed.__file__).read_bytes()) == TYPED_PIN,
         'complete retained COMMON/typed publication readers differ')
    previous.checked_previous()
    need((ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
         'public/typed publication reader differs from executing source')


def typed_function_program(name, replacements=()):
    checked_previous()
    nodes = [node for node in ast.parse(Path(typed.__file__).read_bytes()).body
             if isinstance(node, ast.FunctionDef) and node.name == name]
    need(len(nodes) == 1, 'complete original typed publication function differs: ' + name)
    return service.replace_constants(ast.Module(body=nodes, type_ignores=[]), replacements)


def retained_initializer():
    tree = typed_function_program('retained_initializer', ((1924, current.SOURCE_COUNT, 1),))
    scope = dict(vars(typed), SELF=SELF, EXECUTED_SOURCE=EXECUTED_SOURCE,
                 SCHEMA=SCHEMA, selected=selected, typed=current)
    exec(compile(ast.fix_missing_locations(tree), '<public-typed-complete-constructor-factory>', 'exec'), scope)
    initializer = scope['retained_initializer']()

    def initialize(self, source, expected_head, output, root_git_source):
        initializer(self, source, expected_head, output, root_git_source)
        for name in SUPPORT:
            self.inputs.read(name)
        def committed_bytes(name):
            mode, kind, blob = self.inputs.tree[name]
            raw = original.git(self.source, 'cat-file', 'blob', blob)
            need(mode == '100644' and kind == 'blob'
                 and typed.retained.object_hash('blob', raw) == blob,
                 'complete public/typed historical Git source differs: ' + name)
            return raw
        relation = history.validate_current(committed_bytes)
        self.report['public_typed_source_selection'] = {
            'profile': current.PROFILE, 'source_count': current.SOURCE_COUNT,
            'authority': dict(zip(('bytes', 'sha256'), current.AUTHORITY_PIN)),
            'cold_catalog': dict(zip(('bytes', 'sha256'), current.COLD_PIN)),
            'history': {'path': history.PROFILE, **history.PROFILE_PIN},
            'complete_source_relations': relation, 'support_sources': list(SUPPORT),
            'relations_read_from_complete_committed_git_blobs': True,
            'actual_preparation_outputs_checked_separately': True,
            'historical_physical_capture_rewritten': False,
            'historical_qualification_transferred': False}
        self.save()
    return initialize


def retained_preparation_reader(manifest_pin, contract_pin):
    before = 'complete prepared 1924-source manifest differs'
    after = 'complete prepared public/typed source manifest differs'
    tree = typed_function_program('retained_preparation_reader', ((before, after, 1),))
    scope = dict(vars(typed), selected=selected, typed=current)
    exec(compile(ast.fix_missing_locations(tree), '<public-typed-complete-preparation-reader>', 'exec'), scope)
    return scope['retained_preparation_reader'](manifest_pin, contract_pin)


def check_producer_input(raw, metadata, before, after):
    tree = typed_function_program('check_producer_input', ((1924, current.SOURCE_COUNT, 3),))
    scope = dict(vars(typed))
    exec(compile(ast.fix_missing_locations(tree), '<public-typed-complete-native-packet-reader>', 'exec'), scope)
    return scope['check_producer_input'](raw, metadata, before, after)


def observation_classes():
    checked_previous()
    classes = [node for node in ast.parse(Path(typed.__file__).read_bytes()).body
               if isinstance(node, ast.ClassDef) and node.name in ('Observation', 'CommittedObservation')]
    need([node.name for node in classes] == ['Observation', 'CommittedObservation'],
         'complete original publication class inventory differs')
    tree = service.replace_constants(ast.Module(body=classes, type_ignores=[]),
                                     ((1924, current.SOURCE_COUNT, 4),))
    scope = dict(vars(typed), SELF=SELF, EXECUTED_SOURCE=EXECUTED_SOURCE,
        SCHEMA=SCHEMA, typed=current, selected=selected, export=export,
        retained_initializer=retained_initializer,
        retained_preparation_reader=retained_preparation_reader,
        check_producer_input=check_producer_input)
    exec(compile(ast.fix_missing_locations(tree), '<public-typed-complete-observation-classes>', 'exec'), scope)
    return scope['Observation'], scope['CommittedObservation']


def preparation_program():
    checked_previous()
    return service.replace_constants(previous.preparation_program(),
        ((previous.current.PROFILE, current.OPERATOR_PROFILE, 1),))


def derivation_program():
    checked_previous()
    return service.replace_constants(previous.derivation_program(), (
        ('tools/hia_common_operator_source_derivation.py', selected.SELF, 1),
        ('tools/hia_common_operator_native_prepare.py', selected.preparation.SELF, 1),
        ('tools/export_hia_common_operator_bootstrap.py', export.SELF, 1),
        ('tools/author_hia_typed_native_distribution_frontend.py', FRONTEND_AUTHOR, 1),
        (previous.current.PROFILE, current.OPERATOR_PROFILE, 1),
        ('COMMON_OPERATOR_THIRTEEN_PRODUCTS_PASS', 'PUBLIC_TYPED_THIRTEEN_PRODUCTS_PASS', 1)))


def prepare(source, expected_head, output, root_git_source):
    observation, committed = observation_classes()
    scope = dict(vars(typed), SELF=SELF, EXECUTED_SOURCE=EXECUTED_SOURCE,
        SCHEMA=SCHEMA, selected=selected, typed=current, export=export,
        Observation=observation, CommittedObservation=committed)
    exec(compile(ast.fix_missing_locations(preparation_program()),
                 '<public-typed-complete-pending-preparation>', 'exec'), scope)
    return scope['prepare'](source, expected_head, output, root_git_source)


def derivation_function(manifest_pin, contract_pin):
    checked_previous()
    observation, committed = observation_classes()
    return service.retained_function(typed, 'derivation_function', TYPED_PIN,
        {'SELF': SELF, 'EXECUTED_SOURCE': EXECUTED_SOURCE,
         'SCHEMA': SCHEMA, 'typed': current, 'selected': selected,
         'Observation': observation, 'CommittedObservation': committed,
         'derivation_program': derivation_program})(manifest_pin, contract_pin)


def main():
    checked_previous()
    return service.retained_function(typed, 'main', TYPED_PIN,
        {'SELF': SELF, 'EXECUTED_SOURCE': EXECUTED_SOURCE,
         'prepare': prepare, 'derivation_function': derivation_function})()


if __name__ == '__main__':
    main()
