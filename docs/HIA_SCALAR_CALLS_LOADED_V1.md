# Scalar-call model checks connected to live executable bytes

This explicit profile connects the existing supplied-ELF scalar-call checker to
the exact executable mapping in a Linux x86-64 process. It retains the original
2–4-function, unsigned, straight-line, reachable acyclic call domain. It admits
both repeated calls to the same helper and nested internal returns.

The implementation is in `hepta/hia_safe_core_loaded.py`. It adds an explicit
layout to the existing byte observer and a fresh combined validation API.
The default, leaf and selfhost layouts keep their existing selection and
refusal rules. The original scalar-call Core interpreter, machine interpreter,
ELF acceptance rules, solver obligations and profile budgets are unchanged.

## Fresh semantic check and live binding

Use `validate_loaded_scalar_call_artifact(document, object_bytes, final_bytes,
fd, entry, *, timeout_ms=15000, query_directory=None, memory_fd=None)` with the
original Core and immutable supplied object/final bytes.

The caller independently validates the candidate before loading it, then retains
its sealed descriptor and library reference. The combined API does not load or
invoke code. Each call does the following:

1. Runs the ordinary Core checker and the original independent supplied-ELF
   scalar-call checker, using the supplied bytes. It does not reemit machine
   code or consult a producer result as a proof oracle.
2. Requires all five original obligations to have their exact expected result:
   `caller_contract_nonvacuous` is SAT;
   `machine_memory_access_bounds`,
   `sysv_stack_alignment_and_preservation`,
   `all_inputs_reach_a_terminal_model_outcome`, and
   `core_to_final_image_return_abort_and_caller_bytes` are UNSAT.
3. Binds the checked original input and canonical Core hashes, exact export,
   exact source function inventory, object hash, final-image hash and explicit
   scalar-call layout. The original reachable acyclic call graph and expansion
   metadata remain in the fresh semantic result.
4. Derives the two-to-four function count from the actual checked Core and sends
   it to the original strict scalar-call ELF binder. It observes the caller's
   sealed file, exact exported entry and entire executable segment. This
   includes all internal functions and the PLT, rather than only the entry body.
5. Requires the live file/entry/byte observation to name exactly the same image
   binding as the fresh semantic result. It rechecks semantic-checker sources,
   loaded-observer sources and identified solver bytes after the observation.

The API accepts neither a serialized validation report nor a caller-supplied
export or callee inventory. An earlier successful report cannot stand in for
the fresh check. Results have schema
`hepta.hia.scalar-calls-loaded-validation.v1` and status
`model_checked_and_live_bytes_observed`.

The lower-level `bind_loaded_safe_core_artifact` also accepts the explicit
`hia.scalar-calls.elf.v1` layout with `scalar_call_functions` equal to an exact
integer from two through four. The strict ELF inventory must agree with that
count. Other layouts reject this argument. This byte observer still reports
`semantic_validation_performed: false`: selecting a layout and count alone does
not validate Core.

## Actual operating-system evidence

The original complete-range observation remains in force:

- The retained file must be sealed, have the expected extent and match every
  byte of the checked final file.
- The resolved symbol must be the checked ELF export offset in that exact
  device/inode, rather than another address in the same file.
- Every byte of the one executable segment must have continuous Linux `r-xp`
  mappings with the expected device, inode and file offsets.
- Reading current-process memory must return the exact checked executable
  bytes. A sealed file hash alone is insufficient.
- File/symbol mapping identity and executable permissions are checked again
  after reading memory. Missing evidence causes refusal.
- Only observer-owned descriptor duplicates are closed. A caller may supply
  an already-open read-only, close-on-exec descriptor for its own procfs memory;
  it remains caller-owned.

Before/after reports retain the actual byte hash, extent, exact entry file
offset, mapping identity and complete observed permission ranges.

## Retained normal qualification

`tools/qualify_hia_scalar_calls_loaded.py` builds only the two checked-in normal
examples:

| Example | Actual source calls | Native observations |
| --- | --- | --- |
| `scalar_calls_repeated.core.hepta` | Two functions; the exported u32 function calls the same increment helper twice | Seven boundary/interior inputs, including wraparound |
| `scalar_calls_depth4.core.hepta` | Four functions; three nested calls and exact returns | All 256 u8 arguments for subtraction by three |

For each case, the qualifier retains the original and canonical Core, object,
linked ELF, a fresh pre-load semantic result, five SMT queries for each of the
pre-load/before/after checks, both combined live reports and each finite native
result, plus the actual configured ctypes argument/return ABI and resolved
entry address. No candidate is loaded before the first independent check completes.
The same descriptor and library reference stay alive throughout pre/post
observation and native calls, then are explicitly closed.

The qualifier requires a full expected Git commit and a clean checkout. Raw Git
tree/blob/mode identity is checked before and after execution. Its explicit
execution-source inventory includes every package Python file, the qualifier,
source-identity helper, gate, test, exact examples and producer ABI descriptors;
each must be a member of that commit with its actual bytes. This prevents a
locally added untracked observer or example from acquiring a commit identity.
This source qualification also requires no selected native admission manifest
and no native scope owner before and after execution, using the same boundary
as the retained actual-checker trace qualifiers. A selected native admission
artifact needs its own source-and-loaded-artifact qualification. The combined
API and original production Core admission rules are unchanged.

The original per-query solver timeout is 15000 ms. No CLI option expands this
qualification's profile or raises that timeout.

Run from a clean source checkout, with the original pinned Z3 4.15.4 package and
the ordinary linker installed:

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_scalar_calls_loaded
python -B tools/qualify_hia_scalar_calls_loaded.py \
  --expected-head "$HIA_EXPECTED_HEAD" \
  --output "$HIA_QUALIFICATION_OUTPUT"
```

The output directory must be new and outside the source checkout. The existing
formal workflow runs both commands and retains the resulting artifact. The
gate rejects skips, incomplete test runs, expected failures and other anomalies.

## Scope and trusted components

The all-input conclusions concern the **existing bounded Core/x86 SMT model**.
The five obligations include the modeled stack bounds, SysV alignment and
preservation, terminal outcome coverage, and equality of return/abort/caller-byte
behavior. The original scalar-call profile permits only unsigned types, at most
six scalar ABI arguments, one return and single-block functions. It retains its
call-expansion, text, stack and path budgets and the nonreturning external
`abort` contract. An actual invocation of an abort path is not part of these
normal native observations.

The live observer establishes point-in-time correspondence to the checked
bytes under a sequential conforming host. Finite native calls are a separate
observation; even enumerating every u8 argument is not a proof for every machine
state, caller, operating system or future execution. A hostile concurrent host
or later code/permission change is outside this claim.

The Python Core checker, model interpreter, decoder, ELF parser, live observer,
Z3, CPython, libc/loader, kernel and hardware remain trusted. Neither this change
nor the retained SMT result proves their universal soundness or a complete
hardware ISA refinement.

Owned resources, loans, recursive calls, branching functions and loops remain
outside this scalar profile. The separate Lean resource-graph induction for
returned-loan calls and cyclic CFGs does not become a machine-level theorem by
appearing in the same repository. No whole-language soundness, absolute safety,
production release, adoption or execution authority is asserted.

## Dedicated HIA encoder and checked Worker release

For a trusted x86-64 HIA encoder bundle, supply both an absolute
`--encoding-manifest` and its independently reviewed `--encoding-manifest-sha256`
to `tools/qualify_hia_scalar_calls_loaded.py`. The producer checks the pinned
manifest, source and image. It records the command counts for emission and
re-emission separately, requires matching counts including calls and returns,
and exits the encoder scope before the independent supplied-ELF checks.
The original Core checker and all five obligations stay in force.

The cold native caller gate can build and qualify one encoder and carry its pin
through both fresh Worker cases. Use a new output directory outside the clean
checkout.

```sh
python -B tools/qualify_hia_machine_encoding_native_callers.py \
  --cold-report "$COLD_REPORT" --checked-release-head "$(git rev-parse HEAD)" \
  --evidence "$NEW_EVIDENCE"
```

On GitHub Actions the cold gate requires the current `GITHUB_SHA` automatically.
Development manifests cannot select this gate. See `loaded/report.json`,
`worker-repeated/report.json` and `worker-depth4/report.json` under the evidence
directory. The Worker checks use the same encoder identity with a fresh state
root per case. They exercise the existing checked-release objective, independent
proofs, replay, adoption and invocation after reopening a lease. They do not
establish Runtime MCP transport, authorize a live deployment or certify arbitrary
programs. Default production selection is unchanged.
