"""Explicit request-local VM metadata for the complete retained CLI controls.

Only the one ordinary Machine construction in the full control module is
selected. Its complete AST inverse is checked before execution. The runtime,
control source, original test bodies, every buffer and all execution limits
remain unchanged. Preparation is Python metadata, never native qualification.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from types import ModuleType

from hepta import hia_program_runtime as runtime
from hepta import hia_program_runtime_prepared as metadata
from hepta import hia_program_runtime_dispatch as dispatch
from tools import hia_cli_discovery_source_history as history

SELF = 'tools/hia_cli_discovery_vm_preparation.py'
ROOT = Path(__file__).resolve().parents[1]
EXECUTED_SOURCE = Path(__file__).read_bytes()
SOURCE_PINS = {
    history.CONTROL: '34622c200fc104fcc0f227a05c4e45998e83501eed54306e9b5ae8d4905c8819',
    'hepta/hia_program_runtime.py': '639eb998926598a5af1268098667c419591c3b5da983f008d30e6f9c01f226ca',
    'hepta/hia_program_runtime_prepared.py': '21a5d3f8dd32949448f0d3f05633e11b75abf849ed125414a858aa0f85fd8188',
    'hepta/hia_program_runtime_dispatch.py': 'e81ed17349ca0e62e3a6d8d08a4ab0eab178d14d513ce93536e70fcf5db01264',
}
MACHINE_SELECTION = (
    'machine = _Machine(program, 10000000, 8 << 20, None, 128)',
    'machine = _prepared_cli_vm(program, 10000000, 8 << 20, None, 128)', 1,
)


def require(value, message):
    if not value:
        raise ValueError(message)


class Preparation:
    """One selected controls module owns at most one current program plan.

Each observation still constructs a fresh ordinary Machine. A changed decoder,
program binding, runtime method or word table keeps the existing dynamic path.
The existing dispatch owner checks instruction-time method changes itself.
"""
    def __init__(self):
        self.program = self.prepared = self.plan = None
        self.preparations = self.machines = self.prepared_machines = 0

    def __call__(self, program, *limits):
        if program is not self.program:
            prepared = metadata.prepare_runtime_program(program)
            plan = dispatch.prepare_runtime_dispatch(prepared)
            self.program, self.prepared, self.plan = program, prepared, plan
            self.preparations += 1
        machine = dispatch.fresh_machine(self.prepared, limits, self.plan)
        self.machines += 1
        if getattr(machine, '_dispatch_plan', None) is self.plan and self.plan is not None:
            self.prepared_machines += 1
        return machine

    def report(self):
        return {'preparations': self.preparations, 'fresh_machines': self.machines,
                'prepared_machines': self.prepared_machines,
                'native_execution_qualified': False,
                'whole_native_delivery_qualified': False}


def select_controls(held, original):
    """Capture actual sources once; preserve their normal whole-scope guards."""
    require(held.capture(SELF) == EXECUTED_SOURCE
            and Path(__file__).read_bytes() == EXECUTED_SOURCE,
            'CLI VM preparation source differs from executed bytes')
    for name, expected in SOURCE_PINS.items():
        require(sha256(held.capture(name)).hexdigest() == expected,
                'CLI VM preparation source differs: ' + name)
    for module, name in ((runtime, 'hepta/hia_program_runtime.py'),
                         (metadata, 'hepta/hia_program_runtime_prepared.py'),
                         (dispatch, 'hepta/hia_program_runtime_dispatch.py')):
        require(Path(module.__file__).resolve() == held.root / name
                and Path(module.__file__).read_bytes() == held.capture(name),
                'CLI VM preparation dependency resolved outside current source')
    require(dispatch._ordinary_bindings(),
            'CLI VM preparation requires the complete actual runtime bindings')
    raw = held.capture(history.CONTROL)
    selected, proof = history.selected_ast(
        raw, (*history.CONTROL_EDITS, MACHINE_SELECTION))
    module = ModuleType('tools._hia_cli_discovery_prepared_controls')
    module.__file__ = str(held.root / history.CONTROL)
    module.__package__ = 'tools'
    module._current_capabilities = original._current_capabilities
    module._prepared_cli_vm = Preparation()
    exec(compile(selected, module.__file__, 'exec'), vars(module))
    require(module.VM_LABELS == original.VM_LABELS,
            'CLI VM preparation changed retained labels')
    held.vm_preparation_ast = proof
    held.vm_preparation = module._prepared_cli_vm
    return module

