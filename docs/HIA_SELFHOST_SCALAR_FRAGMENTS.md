# Static proof of eight scalar entries in the complete selfhost compiler

The explicit `hia.selfhost-compiler.scalar-fragment.elf.v1` layout validates
one scalar entry in a pinned full x86-64 compiler shared library. The checker
consumes the complete Core, complete relocatable object and complete linked
image from the direct backend, including its 1 MiB `f0` foreign export. The
qualified artifact is the same image used by the private compiler lifecycle.
No function is extracted, regenerated or patched by the checker.

The source has 126 functions, 1,520 blocks, 8,057 operations and 1,815 call
sites. Its eight scalar exports cover 151 distinct source operations and all
are reachable from `f0`. Forty-six functions have a cyclic block graph.
Function `f45` also calls itself. Those cycles remain outside this proof.

| Entry | Selected source bodies |
| --- | --- |
| `f32`, `f92` | The selected function with forward branches and checked logical right shifts |
| `f66`, `f67`, `f96`, `f97`, `f99` | The selected single-block scalar function |
| `f98` | The original `f98` and its direct callee `f96` |

Use `validate_safe_core_artifact` with the complete assembled Core and the
original byte pair. Explicitly pass `profile_version=2`, `compiler_entry` set
to one of these eight names, `artifact_layout` set to the layout above and
`foreign_buffer_exports=(("f0", 1048576),)`. The last parameter describes the
full build. The checked entry itself is u64 to u64. The original read, write
and trap declarations stay intact. Its finite operation and type inventory
excludes actual resource and buffer use. Other entries, different builds and
additional proof strategies are refused.

The checker verifies the complete symbol partition and all 1,956 object call
relocations against the final text. It decodes every byte of the selected
wrapper and body ranges, keeps their original PC offsets, checks both the
source and machine call closures and enforces exact nested returns. Internal
branches must land in their own decoded function. An all-input model checks
each selected path including stack, ABI state and caller memory. For the
reviewed `SHR RAX, CL` instruction, x86 masks the count to six bits and
preserves flags on zero. The independent Core model traps on counts of 64 or
more. A sixth query proves that neither side aborts, in addition to the five
ordinary Safe Core obligations.

## Qualification and replay

Use a clean checkout, Linux x86-64, the reviewed linker and pinned Z3. Provide
the checked machine encoding manifest and independently recorded digest. Each
output directory must be fresh and outside the checkout.

```sh
python -B tools/qualify_hia_selfhost_scalar_fragments.py \
  --expected-head "$(git rev-parse HEAD)" --output "$OUT/first" \
  --encoding-manifest "$MANIFEST" --encoding-manifest-sha256 "$PIN"
python -B tools/qualify_hia_selfhost_scalar_fragments.py \
  --expected-head "$(git rev-parse HEAD)" --output "$OUT/replay" \
  --supplied-directory "$OUT/first"
python -B tools/run_hia_unittest_gate.py tests.test_hia_safe_core_compiler
```

The first command produces the original complete object and image. The second
reads those same immutable bytes without an emitter or linker. Each command
records the source inventory, exact selected span and call identities, six
SMT2 files per entry and one fresh solver replay per query.

The result assumes control enters the recorded wrapper in the unchanged
image under the SysV caller contract. Dynamic lookup, startup and actual
loading remain outside the scope. The receipt grants no execution or adoption
authority. It proves no semantics of `f0`, no loop or recursive-call property,
and no whole-compiler or whole-language claim.

## Explicit internal buffer closures

Add `--internal-buffers` to both qualification commands above to select the
separate `hia.selfhost-compiler.buffer-fragment.elf.v1` layout. The default
remains the scalar entry selection. The buffer run uses a 60-second budget per
entry and per replay query under the existing validator ceiling. It requires
the same complete source and unchanged original object and image. No hidden
symbol becomes callable through this option.

| Internal entry | Checked behavior |
| --- | --- |
| `f26` | Four iterations of the byte-store loop or an earlier abort |
| `f36` | Eight-byte little-endian store or byte loop with abort effects |
| `f37`, `f38`, `f39` | Little-endian word load, four byte stores, four byte loads and shifts |
| `f15` | Index computation and a nested `f37` read |
| `f35`, `f44`, `f91` | Conditional nested calls with shared caller bytes |
| `f55` | Two calls to `f37` and three to `f36`, including loop paths |

The selected bodies contain 175 distinct Core operations. Of 1,815 syntactic
calls, 801 target this set, including 26 of 50 directly in `f0`. Those counts
do not establish caller preconditions at the call sites. The checked entries
are hidden `__hia_native_fn_N` bodies. The direct API takes the original
Core, object, image and full build exports as above, with `profile_version=2`,
this buffer layout and one of the ten Core names as `compiler_entry`.

The private caller provides an initialized argument vector through RDI and
one writable u64 result slot through RSI. The first two argument words are
the pointer and length of one initialized exclusive mutable loan, followed
by zero, one or two arbitrary u64 words. Live, nonwrapping caller regions
are separate from each other and from the active stack. The loan may be
empty and has the 1 MiB upper bound of this build. Its nonempty base must
be non-null. Offsets can be out of range. A return requires exactly one
result store, regardless of RAX. An abort requires no store to that slot.
As in the other memory profile, an external abort is assumed nonreturning.
The model compares the complete caller byte array even on abort.

The Core model resumes a caller with its saved local variables, the result
and the callee's resulting memory. Machine execution uses the original
linked PCs, stack argument arrays and exact call returns. Both models explore
every branch until a terminal outcome or a path simplified to false.
Exceeding a work or loop budget rejects the proof. The machine backedge
budgets are 4 for `f26`, 8 for `f36` and 24 across `f55`'s three calls.
A symbolic trace can include infeasible branches. Its maximum backedge count
is an exploration statistic. The internal decoder additionally admits the
exact `SHL RAX, CL` encoding, including x86 zero-count flag preservation.
The Core model traps on a shift count of at least 64.

The five ordinary obligations are supplemented by two universal checks of
the modular displacement test against absolute bounds at widths 1 and 8,
plus two satisfiability checks witnessing return and abort. For `f26`,
`f35`, `f36`, `f38` and `f55` a further query witnesses changed bytes on
abort. Each run retains and independently replays all 95 queries.

No call into `f0`, range fill or recursion is admitted by this selection.
The proof provides no execution, lookup, publication or adoption authority.
