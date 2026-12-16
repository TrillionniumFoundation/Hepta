# Explicit expansion of the private-word helper

This candidate applies a source transformation to the complete fixed
128-function compiler. The author authenticates all predecessor HIA and Core
bytes. It replaces each of the 179 calls to `f127` with that helper's four
ordinary operations: wrapping index cast, checked little-endian eight-byte
read, the `0xffffffff` constant, and bitwise AND. Fresh SSA names retain each
call's actual arguments and output name. All functions, including the now
unused helper, all block edges, and all unrelated metadata remain present.

The resulting complete program has 8,724 ordinary operations. It uses the
generic whole-program entry and an explicit two-module partition; every module
must satisfy the unchanged 8,192-operation, 1,536-block and 128-definition-plus-
import limits. Full Core type, effect, SSA, call, CFG and resource admission
precedes projection. The old fixed 127/128 compiler profiles remain unchanged.

Run `python -m tools.generate_hia_private_header_inline_core` to write the
complete HIA, canonical Core, and whole-program partition. Its `--check` mode
rederives and compares complete bytes. The ordinary generic request tool then
accepts either complete HIA or complete linked Core with that partition and
public entry `f0`. The author checks that reversing every expansion restores
the exact complete predecessor Core.

The value relation is conditional on successful helper execution and the same
initialized, readable eight-byte input range. The existing checked load and
mask are retained. Source expansion removes an internal function-call debit
and adds allocated values to the caller's frame. Consequently, finite-budget
trap behavior and stack demand are not asserted equivalent. All ordinary
native compilation, actual compiler output, timing, whole cold execution and
release qualification require their own observations for this candidate.

This author is an explicit development tool for an agent's selected source
change. It adds no hidden emitter pass and selects no installed provider. It
does not claim a general speed improvement or whole-machine safety proof.
