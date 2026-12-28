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
