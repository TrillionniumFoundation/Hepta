# Four-module, pure u32, original stock graph and linked native execution

Detached qualification evidence, not a change to production, default
admission, owner, permission, installation, or tool dispatch. Builds use
unchanged Hepta #1549 commit `50fa70272c8f5528172b644b21d3d5630890e451`,
tree `7525e5bbc2edd81efe5c127950244954aa06df04`. This is additive to the
two-module evidence #1863, not a replacement for the original closed
module validator or general open-import profile.

## Exact experiment

All seven source functions have one u32 parameter, u32 result,
empty effects, no resource/loan operations, and use only constant,
wrapping add/subtract, and statically resolved pure calls. The stock
workspace declarations are consumer-first, with a local forward call:

| Namespace | Function | Formula modulo 2^32 | Module-visible |
|---|---|---|---|
| app | work | 5x+11 | public (ABI) |
| app | alternate | x+8 | public (ABI) |
| beta | scale | 2x+3 | public to modules |
| beta | addthree | x+3 | private local |
| gamma | adjust | 3x+8 | public to modules |
| leaf | twice | 2x | public to modules |
| leaf | bias | x+5 | public to modules |

Graph diamonds converge on the leaf; gamma also calls beta. The native
graph returns the actual provider-first order [leaf,beta,gamma,app].
Six import declarations and eight call references are independently
checked against the actual encoded name table and native output slots.
Six module-visible exports map to only two ABI exports. This retains
actual source-index and signature bindings, not just names or hashes.

The exact original stock seed path from the existing interface tests
was used: `build_seed` then `compile_stage(..., image_format="seed-shared")`
with unchanged original limits and source. No source edits, alternative
compiler, fallback, or broad graph scope were used. Original B0 seed
719784 B SHA256 `453d7169e99cad0d26fa8d888f8607ba756e0c0b054fc171bdff779823509ea7`;
native graph 88396 B SHA256
`b0c888d84dacf24ca391ec6dc36fcdf2e21005476fa3f570aa8c8edce62150b8`.
The user-program workload does not exercise the internals of the
graph compiler's temporary buffers.

The actual native graph output is 256 B (SHA256
`b1b8c56b899c0efba4f83f2ff85965db118806ddd719e8b92ea4418c3535845d`).
The 1324 B graph input and result are included, with exact independent
decoder. Each graph adapter, typed link with existing structural
provenance, legacy link, and both stock public builds invoked the
original native graph once. The direct wire observation additionally
executed the graph once. Inferred adapter signatures were independently
matched to the declared required u32 -> u32, empty effects and
null return-loan signature, SHA256
`5ea06b5b3a5ffe9b07e059cfe35108106e14cc429658682f140933358acc2d52`.
Actual legacy and typed canonical Core are identical:
`d4e03e24c5967637e2b32be6bf471b41a89214505ee74b6f1661a034c8d79c4a`.
All seven function bodies and exact eight origin/reference rows were
independently compared after materialization.

## Actual native observation and proof

Both stock object/shared builds succeeded, with the original graph and
admitted Core, no external compiler for the direct object. Exact
direct x86-64 object SHA256
`a88060725a83e692730d936947f90616020c646783d7e2e2b5b9ab3271fa8c25`
and actual linked ELF shared SHA256
`dff80f1cbb07035bf9ba1bd1fb5be704110dfe926d1a28b9ead270a4fd44418c`.
A sealed exact loaded image was verified before and after execution.
Each ABI export was actually called 4110 times with the independent
formula, 8220 total (edge values and deterministic random u32 inputs).
256 original VM calls match the same independent arithmetic.

Independent Z3 4.15.4 bitvector evaluation of the actual linked Core
finds UNSAT for a counterexample to each of seven formulas, across
all 2^32 inputs. The independent ELF decoder verifies nine functions'
extents, all nonrelocation text bytes, ten exact internal relative
call relocations (eight Core calls plus two ABI entry wrappers) and
seven defensive abort PLT stubs. All ten single-byte changed internal
displacements and three graph/typed-signature/source-origin mutations
are refused by the independent checker and not executed. The stock
backend emits the defensive abort stubs; the user-module source has no
external calls, and none of those stubs executes in the matched
observations. This does not establish a general machine proof or
complete language selfhosting.

Original gate negatives executed: typed import parameter mismatch,
private provider, dependency cycle, unresolved call, unsupported
AArch64 target, and original closed-module validator rejecting
an open import. No failed build output was published. The unsupported
target is not tested through another compiler or loader. Linux x64 is
the only actual machine target for this graph experiment.

The actual terminal JSON uncompressed SHA256
`89bb232887a9a856f9080218d2b37d3cb2e0a4f743df668eb326d8c6bbfaca9e`;
independent link binding JSON SHA256
`d2393f3555c3fe83c68ab715b8850da04ba5ddd77a2b78167b4746ea8596a9eb`.
Private local compiler logs/binaries were retained separately, not
published. No installation, MCP authority, ordinary typed floating
admission, resource ownership, nominal type linking, package discovery,
filesystem locks, or broader target profile is claimed.

## Reproduction

Use a clean, exact #1549 checkout and a fresh isolated output.
```sh
PYTHONDONTWRITEBYTECODE=1 python -B qualify.py --hepta /path/to/exact-1549 --output /path/to/new-output
PYTHONDONTWRITEBYTECODE=1 python -B check_link_binding.py /path/to/new-output --z3-package /path/to/z3-4.15.4
```
The checker can also verify the retained published `actual/` artifacts
without executing the loaded machine image again. The first command
must keep the original source, resource, admission and output gates.
