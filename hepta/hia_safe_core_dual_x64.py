"""Foreign-memory bridge for the explicit NEW dual-borrow machine model."""
from .hia_safe_core import ARTIFACT_OBLIGATIONS, require
from .hia_safe_core_dual_memory import DualBorrowedMemory
from .hia_safe_core_x64 import Executor


class DualExecutor(Executor):
    """Keep the original abstract stack; check both foreign ranges per access."""

    def __init__(self, theory, binding):
        require(type(theory.dual_memory) is DualBorrowedMemory and len(theory.words) == 4,
                "dual machine needs the exact four-word source binding")
        super().__init__(theory, binding, theory.words, None,
                         word_memory_forms=True, dual_q32_forms=True)
        self.dual_memory = theory.dual_memory

    def memory(self, state, address, size, value=None):
        if self.offset(address) is not None:
            return super().memory(state, address, size, value)
        require(type(size) is int and size in (1, 8), "unsupported dual machine access width")
        if value is None:
            allowed, result = self.dual_memory.load(state.memory, address, size)
        else:
            # The old instruction interpreter passes a full register for MOV8.
            stored = self.z.Extract(7, 0, value) if size == 1 else value
            allowed, result = self.dual_memory.store(state.memory, address, size, stored)
        self.faults.append(self.z.And(state.path, self.z.Not(allowed)))
        state.path = self.z.simplify(self.z.And(state.path, allowed))
        if value is None:
            return result
        state.memory = result
        return None

    def caller_assumptions(self):
        z, t = self.z, self.t
        return [z.UGE(self.sp, t.bv(16384)), z.ULE(self.sp, t.bv((1 << 64) - 16)),
                self.sp & t.bv(15) == 8,
                *self.dual_memory.stack_disjoint_assumptions(self.sp)]


def dual_obligations(theory, machine, reference, observed):
    """Construct every obligation; do not run a solver or issue a receipt."""
    z = theory.z
    rc, ra, rv, rm = theory.merge(reference)
    mc, ma, mv, mm = theory.merge(observed, allow_empty=True)
    false = z.BoolVal(False, ctx=theory.ctx)
    obligations = [
        ("caller_contract_nonvacuous", z.BoolVal(True, ctx=theory.ctx), "sat"),
        ("machine_memory_access_bounds", z.Or(*machine.faults, false), "unsat"),
        ("sysv_stack_alignment_and_preservation", z.Or(*machine.abi_faults, false), "unsat"),
        ("all_inputs_reach_a_terminal_model_outcome", z.Or(z.Not(rc), z.Not(mc)), "unsat"),
        ("core_to_final_image_return_abort_and_caller_bytes",
         z.Or(ra != ma, z.And(z.Not(ra), rv != mv), rm != mm), "unsat"),
    ]
    require(tuple((name, expected) for name, _, expected in obligations) == ARTIFACT_OBLIGATIONS,
            "dual obligation inventory differs from the full original-strength contract")
    return tuple(obligations)
