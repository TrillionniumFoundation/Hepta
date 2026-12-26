"""Optional instruction emulation. These are neither host nor device observations."""
import unittest

from experiments.hia_plan_selection import replay as r
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_program_native import emit_program_machine
from tools.hia_portable_scalar_emulation import _linux_image, _call


class InstructionTests(unittest.TestCase):
    def test_linux_x64_and_arm64_defaults(self):
        program = r.assemble_program((r.HERE / "choose.hepta").read_bytes())
        for x86, emit in ((False, emit_program_aarch64_direct), (True, emit_program_machine)):
            code, entry = _linux_image(emit(program).object_bytes, "choose", x86)
            for args in r.controls():
                self.assertEqual(_call(code, entry, x86, args), r.oracle(args))
