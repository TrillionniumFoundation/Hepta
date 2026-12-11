# Separate selfhost delivery and proof profiles

The semantic union of main `3a418e4cd05aab4fd255be9631b013bb2244eb31`
and the audit source `be174fa6bae8bed5b646572a9707951dbe56c5c1` preserves
two different opt-in protocols. Neither selection is an alias for the other.
The default selfhost object protocol keeps its original receipt shape.

| Contract | Pinned scalar delivery | Pure-u8 body/wrapper delivery |
| --- | --- | --- |
| Administrator selector | `hepta.hia.agent.selfhost-shared-scalar.v1` | `selfhost-scalar-shared-v1` |
| Additional linker selection | Absolute path and SHA256 are required | These flags are rejected; the fixed helper records its GNU ld identity |
| Output kinds | Object or shared | Shared |
| Emit result marker | `delivery_profile` | `selfhost_delivery_profile` |
| Inner build schema | `hepta.hia.agent.selfhost-linked-build.v1` | `hepta.hia.agent.selfhost-shared-build.v1` |
| Independent proof method | `independent_selfhost_scalar_machine_validation` | `independent_selfhost_scalar_shared_validation` |
| Proof Core scope | One unsigned/bool acyclic v8 function, at most six ABI words, sixteen blocks and sixty-four operations | One pure u8 parameter/result, one straight-line v8 block and sixty-four operations |
| Fixed ELF binder | `hia_safe_core_selfhost_elf.py` | `hia_safe_core_selfhost_leaf_elf.py` |
| Artifact profile constant | `SELFHOST_SCALAR_ARTIFACT_PROFILE` | `SELFHOST_LEAF_ARTIFACT_PROFILE` |
| Service evaluation, adoption and rollback | Unavailable | Unavailable |

The wire schema rejects either marker on direct output or unlinked selfhost
output, and rejects both markers on the same result. Selection validation
precedes manifest access. A proof's method, source inventory, artifact layout,
subject and original deadline remain bound to its selected protocol. No proof
receipt supplies a caller-selected decoder, linker or loader.

The broader delivery's emitter admits more types and ABI parameters than its
independent proof profile. Successful emission does not widen the proof. The
pure-u8 route performs fresh supplied-byte validation before publication; a
later explicit refinement request runs another fresh proof. Both remain
conditional on the documented Python/model/solver/caller/loader assumptions.

## Test preservation and qualification

Both source branches used a class named `AgentSelfhostSharedTests` in the
same module, but with different fixtures. The audit module stays at
`tests.test_hia_agent_selfhost_shared`. Main's complete module is retained as
`tests.test_hia_agent_selfhost_shared_narrow`, preserving its ten original
method bodies, fixture code and assertions. The module prefix is the only
test-ID relocation. Both modules are named in the native workflow.

The original formal modules remain, with the main scalar-leaf-immediate and
pure-u8 shared modules added. `tests.test_hia_safe_core_profile_union` checks
decoder/layout combinations introduced by the union.
`tests.test_hia_agent_selfhost_profile_union` checks selection, proof routing,
catalog marker separation and unchanged lifecycle guards without executing
native code. These controls supplement the original tests.

The source declaration is not a successful runtime qualification. A changed
union must pass its own frozen-source cold build, original native/formal gates
and paired Runtime integration before their outcomes can be attributed to it.
Evidence for either parent remains evidence for that exact parent.
