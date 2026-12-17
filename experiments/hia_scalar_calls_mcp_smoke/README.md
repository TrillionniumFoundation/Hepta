# Explicit scalar-call proof through the real Runtime transport

This is an additional, independently versioned orchestration scenario. The
original exact-pair gate and all its 121 checks remain required. Neither product
checkout is modified by this client. The production source pair is:

| Role | Commit |
| --- | --- |
| Hepta | `e44063a7f2c0abb4ebbf78fef69df53be02cc8b6` |
| Runtime | `8324f4eefa07164cb544026735492103998f099d` |
| Original orchestration baseline | `e69650b6a65e9f84169d5da66d634b50b90d5ce6` |

The earlier 121-check pair used Hepta `fb81e9f`, before the explicit Agent receipt
consumer was added. R6's 13 scalar-call integration tests exercise actual
`HIAAgentService` and retained proofs, but use its direct Python service API.
Those observations do not establish Rust MCP and SSH routing for the new method.
The original tool-only `Session.verify` selects `profiles["validation"]`; it does
not silently choose `validation_scalar_calls`.

## Exact scenario

`run.py` reuses the selected Runtime commit's existing source-admission checks,
disposable OpenSSH fixture, stdio MCP transport, owner-report capture and local
consumer process protocol. It authenticates the reused fixture against its Git
bytes before importing it. It refuses execution outside an explicitly authorized
disposable GitHub-hosted Linux x86-64 runner. It does not alter a live service.

The worker is installed without a native-helper, selfhost, ARM or Typed selector.
Discovery must show the canonical `hia-direct` compiler and
`hepta.hia.program.direct-linux-x86_64.v1` backend. The client reads the issued
`validation_scalar_calls` reference and its retained profile body, rather than
manufacturing a profile-reference digest or changing the default validation.

The source contains exactly two reachable functions. `helper` adds one with u32
wrapping semantics. The only public export, `entry`, is deliberately last in the
function array and calls `helper` twice. Through actual Rust MCP and SSH workers,
the client imports and admits this Core, emits a canonical shared ELF, and asks
for the one `lowering_refinement` claim with `base_program: null`. The proof must
bind the complete supplied final image to public `entry`, internal order
`[helper, entry]`, and method
`independent_scalar_call_supplied_elf_validation`.

Replay is observed at two different layers:

1. A Rust controller restart replays the exact request/key and leaves the original
   owner job set unchanged.
2. A separate disposable controller and remote-owner namespace deliberately
   launches one fresh SSH worker. The HIA state directory, full worker profile,
   arguments and request key remain identical. Both original and fresh jobs must
   have distinct job identities and complete request/profile/source-bound worker
   reports. This is a deliberate replay of a known completed request, not a retry
   of an unknown operation under a replacement request key.

Actual `hia_evaluate` subsequently runs the same retained shared image on inputs
`0`, `35`, and `UINT32_MAX`, with independent declared expectations `2`, `37`, and
`1`. Actual `hia_adopt` consumes the proof again. A separate authorized local
consumer process acquires the adopted generation, invokes `entry(35)`, observes
`37`, releases its lease, and verifies that the released lease is refused.
**The lease methods are not public MCP tools.** Their separate process and direct
consumer API are recorded explicitly in the report.

The negative controls preserve their distinct meanings:

- The old validation profile remains unsupported for the two-function program.
- `hia_evaluate` with only Core admission, or with that unsupported old proof,
  rejects the missing exact proved acceptance claim.
- An isolated internal-store fixture changes only an actual retained evidence
  document's `method`, reissues the two affected artifact references, and sends
  the altered receipt to actual `hia_evaluate`. The SSH worker must reject it
  with `E_HIA_PROOF_SCOPE`. This models a retained-metadata fault; it is not a
  public API for manufacturing proofs and does not overwrite the original proof.
- Adoption without the proof also fails and leaves the target slot at generation
  and epoch zero.

The three evaluation refusals must leave the original native execution budget
counter at zero with no owner. Every positive evaluation and lease observation
must confirm termination. Closing the Rust controller or authorized consumer
with a nonzero or unavailable exit code makes the whole smoke `HOLD`.

## Evidence and limits

The added workflow step runs independently of the original cold/language/Typed/
121-check sequence, whose command is preserved verbatim. All stages must succeed
for the combined stage report to say `PASS`. Existing compiler, cold replay,
worker, proof, context and native-call limits are unchanged; the full job's
60-minute limit is also unchanged. A failed smoke cannot excuse a failed original
gate or be substituted for one.

The new artifact directory retains the exact client, tool request/response
journal, all Rust MCP envelopes, source and binary identities, discovered
profiles, original owner status and full worker outputs, proof/evaluation/adoption
references, lease observations and cleanup results. After owned workers and the
consumer have stopped, it retains a diagnostic byte copy of HIA state and query
artifacts. These copies do not preserve original inode custody and grant no
execution authority. SSH private keys remain outside the uploaded directory.

`check_contract.py` is a separate local preflight for the new fixture, discovery
reader, proof reader and wrong-method fixture. It uses the exact selected HIA
service, an emitted but unexecuted ELF, actual proof checking, three Core VM
oracle inputs and rejection controls. It explicitly records zero Rust MCP,
SSH and candidate native calls. A preflight pass does not qualify `run.py`'s
transport or lease; those require an original completed GitHub smoke report.

This small bounded scalar-call profile does not establish a proof of the full
compiler, borrowed-memory code, loops, recursion, all machine instructions or
all devices. The hosted Python worker and orchestration remain part of the
observed system.
