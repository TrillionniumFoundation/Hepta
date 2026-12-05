"""Run both complete main deadline methods against the current product.

The original advanced caller module remains byte-identical for its separately
bound historical source domains. This additive profile reads a complete, pinned
main module and executes its two changed methods without editing their bodies,
assertions, budgets, or clocks. The shared real setup is independently compared
with main before use; no product result is substituted.
"""
import ast
from hashlib import sha256
from pathlib import Path
import unittest

from tests import test_hia_agent_native_tools as current

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / 'tests/fixtures/hia_main_deadline_8766ad36.py.txt'
MAIN_COMMIT = '8766ad36c5ef20ed292fa996316de0b7e9d995ca'
MAIN_PIN = {'bytes': 43823, 'sha256': '6c86406e8d171a9a97e7b83e2a8772fa1220c5b5243d180ae1a0908c7fa90f69'}
METHODS = (
    'test_expired_evaluation_is_rejected_before_any_reference_or_native_runner',
    'test_reference_loop_cannot_restart_or_overrun_frozen_context_deadline',
)


def admitted_methods():
    raw = FIXTURE.read_bytes()
    if {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()} != MAIN_PIN:
        raise ValueError('complete main deadline module differs')
    tree = ast.parse(raw, filename=str(FIXTURE))
    helpers = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'AgentToolCase']
    live_tree = ast.parse(Path(current.__file__).read_bytes())
    live_helpers = [node for node in live_tree.body if isinstance(node, ast.ClassDef) and node.name == 'AgentToolCase']
    if len(helpers) != 1 or len(live_helpers) != 1 or ast.dump(helpers[0]) != ast.dump(live_helpers[0]):
        raise ValueError('current real caller setup differs from complete main setup')
    classes = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'NativeLifecycleTests']
    if len(classes) != 1:
        raise ValueError('main native lifecycle class is not unique')
    methods = [node for node in classes[0].body if isinstance(node, ast.FunctionDef) and node.name in METHODS]
    if sorted(node.name for node in methods) != list(METHODS):
        raise ValueError('complete main deadline method inventory differs')
    namespace = dict(vars(current), __name__=__name__)
    # Compile the exact admitted AST nodes. Every original assertion remains.
    exec(compile(ast.Module(body=methods, type_ignores=[]), str(FIXTURE), 'exec', dont_inherit=True), namespace)
    if FIXTURE.read_bytes() != raw:
        raise ValueError('main deadline fixture changed during admission')
    return {name: namespace[name] for name in METHODS}


class MainDeadlineFixtureTests(current.AgentToolCase):
    def tearDown(self):
        try:
            super().tearDown()
        finally:
            admitted_methods()


for _name, _method in admitted_methods().items():
    setattr(MainDeadlineFixtureTests, _name, _method)


if __name__ == '__main__':
    unittest.main()
