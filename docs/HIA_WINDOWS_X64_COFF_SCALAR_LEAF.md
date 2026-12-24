# Experimental Windows x64 direct COFF leaf objects

This separate, opt-in hosted API is a bounded step toward Windows native
support. It does not modify the generic CLI/Agent/Worker target registry,
which continues to reject Windows routes. It does not install or execute
anything on Windows, nor emit a PE executable/DLL or provide a full Windows
backend.

## Scope and contract

- Input: immutable, at most 128 KiB primitive `hepta.hia.program.v8` Core JSON
  after the ordinary Core verifier; exactly one effect-free, public ordinary
  C-compatible function and exactly one straight-line entry block.
- Signature: 0–4 unsigned 64-bit integer arguments and one unsigned 64-bit
  result; at most three SSA operations (`const`, `int.add.wrap`,
  `int.sub.wrap`, `int.mul.wrap`) and a scalar return. Extra arguments, types,
  effects, control flow, imports, native selection, machine-plan or linker
  options are unsupported and not silently interpreted otherwise.
- Direct lowering uses Microsoft x64 argument registers RCX, RDX, R8, R9,
  volatile temporaries RAX, R10, R11 and RAX return. No body memory access,
  frame allocation, stack spill, call or nonvolatile GPR use occurs. The final
  RET assumes a valid ABI caller's return address. No assembler, external
  linker, LLVM or alternate backend participates in emission.
- Output: ordinary deterministic AMD64 COFF object, one executable/read-only
  .text section, exactly one ordinary external function beginning at offset
  zero, no imports, relocations, line records or extra sections. The
  independent parser checks all supplied bytes, including padding and the
  exact symbol/string table. No PE optional header, image or loader exists.
- Independent exact REX/opcode/ModRM decoder admits only register MOV/MOVABS,
  ADD/SUB/IMUL and a sole terminal RET. It independently models all scalar
  initial GPR bit-vectors and validates full RAX result equivalence and
  nonvolatile GPR/RSP preservation before RET with pinned Z3 4.15.4. Missing
  solver, rejection, SAT counterexample, unknown or timeout is never success.
  The checker never calls the producer or executes the object. Receipts retain
  exact Core, object, source and solver file identities plus SMT queries.
- The public build API requires successful proof of independently supplied
  object bytes before new-path-only publication. Publication uses Hepta's
  existing verified local hard-link writer on an eligible hosted filesystem,
  with an existing ordinary parent directory. No replace or symlink-parent
  path is admitted. The timeout parameter bounds the proof, not producer or
  whole-process execution. Source snapshots are not loaded-memory attestation.

Reference: [Microsoft x64 calling convention](https://learn.microsoft.com/en-us/cpp/build/x64-calling-convention),
[Microsoft x64 register conventions](https://learn.microsoft.com/en-us/cpp/build/x64-software-conventions),
and [Microsoft PE/COFF layout](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format).
The proof is scoped to the identified Python/Z3 models and the stated caller
preconditions, not a complete Intel ISA or Windows ABI theorem.

## Explicit API

```python
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_api import (
    build_windows_x64_scalar_object, validate_windows_x64_scalar_object,
)

core = assemble_program(
    b"""hia-asm.v1 hepta.hia.program.v8 example
fn win_add(x:u64,y:u64) -> (u64) effects() entry(entry)
block entry(x:u64,y:u64)
  sum:u64 = int.add.wrap(x,y)
  ret(sum)
end
"""
).canonical_bytes
receipt = build_windows_x64_scalar_object(core, "win_add.obj")
proof = validate_windows_x64_scalar_object(core, open("win_add.obj", "rb").read())
assert receipt["ok"] and proof["ok"]
assert proof["status"] == "smt_validated_not_executed"
```

This intentionally does not add Windows to `build_core(...)`,
`hia build`, native helper owners, MCP, or the installed producer/validator
catalog. Those surfaces must have their own explicit contract and validation.

## Bounded test evidence, 2026-12-24

Candidate derived from Hepta `1df0c41da797a47f6c62732482bec9052414620f`
(tree `462bbb1520b75585f34f691f5f9763d6f2233d46`). Seven regression
tests cover the explicit API, deterministic objects, proof, wrong semantics,
malformed layouts/instructions, unsupported input/selection, and publication
refusal. The seven independent leaves used for diagnostic checks were:

| Fixture | Bytes in text | COFF SHA-256 |
|---|---:|---|
| constant_return_long | 11 | `8c53c5d28ad120b781798159764c559d249b84d459feca11ada948fc565a8d79` |
| identity | 4 | `7493d209312546f09e3fe1ee4be5551ad28c7e70922dc6dc1525ab2b692c1628` |
| win_add | 7 | `0076e10d5ca0320629f8b6a0a8430d9679978de67abfa5cc8c5068e9494472c4` |
| sub_leaf | 7 | `44deac7f894b1c45064190fd93ef95179ca58000aee8b90de44aa090752b6925` |
| mul_leaf | 8 | `39c63e3c1b8c663eb8f3048aac56b2eb9eef5197dac59365f5467cdfbeba6e40` |
| quad_leaf_long | 23 | `14c9da46a7e6e149640bc648307bf33cff8b58f87bf4707753ac0eda646b3647` |
| literal_chain | 27 | `2d110472b82bc257230e16535d6a281836a3b69cf8430145668409bf7fcdef40` |

All seven exact objects received two UNSAT obligations (14 total).
GNU binutils 2.44 independently identified seven ordinary
`pe-x86-64` COFF objects, one external function, readonly executable text;
its explicit relocation report contained no relocations. This is independent
container/disassembly inspection, not a Windows linker/loader check.

A disposable Linux x86-64 observer with reviewable sources under
`tests/fixtures/hia_windows_x64_coff/` executed the exact seven
supplied text spans in private RX pages after closing write access. A fixed
allow-list refuses any other text before mapping. Per leaf, 400 input cases
matched an independent unsigned arithmetic oracle with eight GPR nonvolatile
canaries, restored RSP and four unchanged caller-home-space canaries.
All 2,800 guarded calls and 14 before/after exact private RX text observations
were independently read back. Passing these proves neither Windows runtime
availability nor Windows PE-linking, loader behavior, loaded-Windows bytes,
unwind/SEH, full ABI or release qualification. Only the Linux execution of
the bounded Microsoft-register leaf bodies was observed. No user device was
rebooted or modified.

Reproduce on an eligible Linux x86-64 host with the pinned Z3 and GCC:
```sh
PYTHONPATH=.:tests python -m unittest discover -s tests -p test_hia_windows_x64_scalar.py -v
# The diagnostic is optional and separate from ordinary object validation.
out="$(mktemp -d)"
export out
PYTHONPATH=.:tests python - <<'PY'
import os
from pathlib import Path
from hepta.hia_core_api import build_windows_x64_scalar_object
from test_hia_windows_x64_scalar import fixture_cores
root = Path(os.environ["out"])
for index, raw in enumerate(fixture_cores()):
    receipt = build_windows_x64_scalar_object(raw, root / f"leaf{index}.obj")
    assert receipt["ok"] and receipt["validation"]["ok"]
PY
objdump -f -h -t -d -r "$out"/leaf*.obj
gcc -Wall -Wextra -Werror -O2 tests/fixtures/hia_windows_x64_coff/driver_linux.c \
    tests/fixtures/hia_windows_x64_coff/observe_linux.S -o "$out/diagnostic"
"$out/diagnostic" "$out"/leaf[0-6].obj
```

Residual work: actual Windows runner and loader/linked-byte qualification,
MSVC/LLD linker acceptance, PE executables/DLLs and unwind metadata,
beyond-four-argument calling convention, narrower/wider integer widths,
pointers/resources/FFI, structured Core, control flow, module imports/exports,
hosted release packaging and installed/Agent/MCP discovery, and HIA-native
selfhost/validation owners.
