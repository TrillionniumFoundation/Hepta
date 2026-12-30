# Locating the 57 registered HIA traps on Linux x86-64

The [original call experiment](../hia_additional_calls/README.md) recorded
57 expected SIGILL exits. Its native ABI has one `UD2` encoding for several
causes, as described in [the trap fixtures](../../tools/hia_selfhost_traps.py).
The [new record](result.json) pairs each fresh exit with a source location
and a prediction of the first reachable `UD2` in those exact object bytes.
**The native process reports SIGILL only.** The location comes from a
separate offline model. The physical faulting instruction remains unobserved.

The affected set spans 11 objects and 21 path-and-export pairs. There are
29 distinct Core locations. Distinguishing the source and destination
checks of the two range operations gives 31 location-and-reason pairs.
They map one-to-one to 31 distinct object digest and `.text` offset pairs
in this corpus.

| VM code | Failing Core operation | Calls |
|---|---|---:|
| bounds | `buffer.store` byte index | 22 |
| bounds | `buffer.load` byte index | 20 |
| bounds | `buffer.copy_range` size | 3 |
| bounds | `buffer.move_within` size | 3 |
| bounds | `chain.head_read` on an empty chain | 1 |
| overflow | `int.add.checked` narrowing to u32 | 1 |
| user | Explicit `trap` terminator | 7 |

For `increment(4294967295)`, the unsigned addition fits a 64-bit register.
The subsequent equality check compares 0 against 4294967296 after
truncation. The model falls through to `UD2` at `.text+70` (decimal).
In `copy_offset`, a count of 5 exceeds a destination remainder of 4 at
`.text+668` for arguments `(5,1,0,5,0)`. For `(7,0,3,5,0)` it instead
exceeds a source remainder of 4 at `.text+706`. Both calls yield SIGILL.

## Reproduce

Use the trusted source tree and 61-object inventory from
[the original replay](../hia_additional_calls/README.md), a clean
Linux x86-64 environment with Debian GNU binutils 2.44, and the same
Python dependencies. Run from the repository root. `ROOT` points to
the trusted source tree, `OBJECTS` to its regenerated object directory
and `PYTHON` to the interpreter. Use `--calls DIR` only if the prior
experiment is outside its sibling directory.

```sh
set -eu
ulimit -c 0
D=experiments/hia_trap_locations
env -i PATH=/usr/bin:/bin LC_ALL=C "$PYTHON" -IB "$D/verify.py" "$ROOT" \
  experiments/hia_x64_additional/products.json "$OBJECTS" > replay.json
cmp replay.json "$D/result.json"
```

The driver pins the earlier test harness and results, the product
receipt, the 61 sources and objects, and the checked VM modules. It
relinks the 11 relevant objects, checks all linked digests, regenerates
the ordered VM cases and verifies the prior observation transcript
digests for each affected export. No native case runs until those
checks and all offline model checks pass. The previous harness calls
each selected entry once per case in a resource-limited child, with
buffer canaries on `read_byte`. There are 57 trap cases and 20 normal
controls, the first previously registered return for each eligible
export. `chain_empty_head` has no return case. There is no installation
of signal handlers, debugger, process tracing, code patching or arbitrary
native test input.

## Evidence and limits

- [The VM observer](origin.py) records each failing instruction or
  explicit terminator and its dynamic operands or selected branch edges.
  It preserves the VM's own operation and transfer semantics. It repeats
  the check on upgraded Core where the verified digest changed.
- [The offline model](machine.py) checks ELF section bytes against GNU
  objdump, allowing only the linked displacements of external calls.
  It decodes the reached instruction bytes from each SysV export, using
  synthetic memory and integer flags. It stops at the first `0f 0b`.
  Unsupported reached encodings or unmodelled memory accesses fail closed.
  For `read_byte` even a simulated payload access before trapping fails.
- [The comparison](verify.py) matches 122 evaluated skip-`UD2` guards,
  including the successful checks preceding failure. For the seven
  explicit traps it also matches all 14 selected boolean edges and the
  final direct jump. All 171 in-memory negative controls fail as intended
  when moving a location by one byte, changing a final comparison operand,
  or substituting a wrong cause. No altered image runs.
- `source.location` contains the function, block and zero-based Core
  operation index or `term`. `case` is the zero-based prior test index.
  `predicted_ud2` and branch offsets are decimal, relative to `.text`.
  Each `gates` tuple gives a skip branch, whether it was taken, the
  flag-producing operation and its two operands. `path_sha256` hashes
  successive compact JSON arrays of relative offset and lowercase
  instruction hex, one per line including the terminal `UD2`.
- The 3,402 model steps assume successful small zeroed allocations,
  valid caller buffers, adequate stack space, standard SysV imports
  and the selected x86-64 integer semantics. The VM, disassembler,
  toolchain and harness remain trusted. This bounded comparison cannot
  exclude an unrelated fault in a real process or establish a general
  compiler correctness or safety theorem.
