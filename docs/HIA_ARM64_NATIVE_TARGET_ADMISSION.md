# HIA finite ARM scalar-target admission

This is a separate, explicit HIA owner for the six target predicates currently
implemented by `hia_arm64_scalar._checked_scalar`. It consumes actual Core JSON
bytes and decodes its own bounded arena. A host-supplied vector of precomputed
policy decisions is not an input to this ABI.

The target domain is primitive Core v8, one function and one block, no effects,
one result, at most six parameters and 64 operations, `u8/u32/u64`, and `const`
or unsigned wrapping add/sub/mul. The policy preserves the original order:
schema/function inventory; ordinary scalar export; unsigned register ABI;
block inventory; bounded straight-line return; operation/output types.
Implicit exports use all Core scalar types before the narrower unsigned ABI
check. A signed or Boolean signature therefore keeps its original diagnostic.

The public caller must first complete whole Core admission and immutable input
identity checks. A successful target status is not Core admission: for example,
the target policy alone does not establish the existence of a returned SSA
value. This distinction is covered by an independent ordinary-Core VM control.
The existing `HIALOW01` packet API retains its representation-only semantics.

The image uses the existing source/output/workspace pointer-length ABI and the
JSON decoder's arena sizing. Limits remain 8 MiB, 262,144 nodes and depth 64.
Statuses 1 through 6 map to the six original target messages. The separate raw
ABI refusals `0xfffffffb` through `0xffffffff` cover malformed representation,
duplicate decoded keys, insufficient scratch, structural limits and JSON syntax.

`Arm64ScalarTargetSelection` pins manifest, installed HIA source, image and
compiler identities. Mapping an image is not an admission observation. The
builder accepts only a matching completed cold qualification for the exact
current source; a previous source's cold result cannot build this new owner.

The initial component is **source-only and unqualified for native use**. It
does not activate an MCP route or extend the existing six-owner composition.
Integration requires a new explicit owner/profile and same-call target evidence
at every existing common admission site. No successful historical six-owner
receipt may be relabeled as a seven-owner observation.

The new ordinary-Core VM fixtures normally use a 3,000,000-step observation
budget. The 65-operation witness exhausted that budget; its separate semantic
observation uses the VM's existing legal 10,000,000-step ceiling. This is a new
fixture's explicit bound, not a change to existing tests, the interpreter's
maximum, or any production/cold/native deadline. The shorter failed observation
remains a recorded cost limitation and does not become a successful native run.

The existing ARM context deadline remains 60,000 ms. Additional target-policy
calls must be observed and charged to existing clocks; no retry, new context or
deadline extension grants qualification. No ARM target execution, final linked
image refinement, whole-language safety, or complete backend closure is claimed.
