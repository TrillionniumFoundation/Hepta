# Explicit SSE2 selection: source-only candidate

This candidate adds an explicit **SSE2, unroll 1 or 4, byte-tail** route through the existing native object producer, supplied-byte checker, proof coordinator, public CLI and report writer. Its sole source baseline is commit `2a03549ad6e9a6bf616a182b3888d10bdb2e134b`, tree `b18e30cf14f211b24b94ae4122ca40c3ac5132d8`. The complete 25 author, checked-HIA, hosted-bridge and test files are pinned in [SOURCE-PINS.json](SOURCE-PINS.json).

**This is a source-only draft.** The new native compiler/producer/linker/prover path has not run. No new package, whole proof, whole study, provider use or performance result is qualified. Complete economic cost remains null.

## Why this candidate is needed

The frozen original package exposes SSE2's original unroll-4 byte-tail producer through its native shared build route. It does not expose the explicit unroll-1 selection required by the larger public kernel matrix. Reusing an old Python emitter under a native label would not supply that missing native entry. This candidate carries the selection through the existing checked HIA and native driver, while the retained Python CLI bridges explicitly remain Python builder routes.

The original `379b6828bbd73513ad420a99e108cb75ab9eb578d4611f6cd1a7a3a3dbd19bc0` package, all original benchmark rows and their original labels remain unchanged. The 2,489-row matrix, including its 1,242 unsupported rows, is not rewritten by this source change. A future package/profile must bind an actually built candidate and its full original observations before any newly supported row can be assessed.

The independent original 77-case package attempt remains **FAILED, exit 2, 0/77 validation cases attempted**. Its complete terminal archive is retained in PR #1164. The ABI repair in that PR is a separate change; its source-staging job `1a241357aad-e37d-9c20` remains UNKNOWN and its revised native 77-case episode has not started. Neither historical episode is evidence of this selector candidate's execution.

## Public and native path

The public options must appear together:

```text
--backend auto --kind shared --target-isa sse2 --simd-unroll 1 --simd-tail byte
--backend auto --kind shared --target-isa sse2 --simd-unroll 4 --simd-tail byte
```

Missing pairs, other unroll/tail values, a different target ISA, object output, or another backend are rejected. The native argument transport turns a valid pair into one fixed private kind. No separate untrusted flag is passed to the private object builder.

| Boundary | Original route | Explicit route |
| --- | --- | --- |
| Private kind | Original ISA kind | `sse2-u1-byte` / `sse2-u4-byte` |
| Driver identity | Original argv0 | `hia-build-verified1a` / `hia-build-verified1d` |
| Object frame | `HIASIMC1`, total name length + 32 | `HIASIMC2`, total name length + 48 |
| Selector fields | Original ISA word | ISA=1, unroll=1/4, tail=1 |
| Proof request | `HIASP001/HIASP002` | `HIASP003/HIASP004` |
| Machine query | `HIASMOC1` | `HIASMOC2`, exact word 65793 or 66561 |
| Proof receipt | `HIASIMR1/HIASIMR2` | `HIASIMR3/HIASIMR4` |
| Shared report | `hepta.hia.verified-simd-build.v1` | `hepta.hia.verified-simd-build.v2` |

The selected profile is checked at the object frame, complete text grammar, proof request, machine query, native driver state, receipt, and report context. The receipt's actual unroll is preserved at word offset 40. The selected native route does not first try scalar lowering and does not fall back to a different profile after refusal. The report distinguishes the requested selection and the original selection-refusal inventory.

For unroll 1, the SSE2 producer omits the unroll-4 superblock and its extra accumulation/merge structure. The checker uses the corresponding complete instruction/control-flow grammar. Its linked-byte and abort-relocation checks remain in the path. The data-obligation author appends the three selected SSE2 profiles while preserving the original nine ISA/shape profiles and their block ordering.

The three unroll-1 role sequences are:

| Kernel | Roles |
| --- | --- |
| sum | 1, 2, 3, 5, 6, 31, 32, 43, 47, 52 |
| zero | 1, 2, 3, 5, 6, 31, 32, 43, 47, 52 |
| copy | 1, 2, 3, 5, 6, 31, 32, 43, 52, 53 |

Roles 4 and 42 cover structures absent from the selected one-vector loop; the zero profile also omits its absent four-accumulator merge role 44. Actual complete role execution and final proof receipt still require the native proof path. A finite role-table comparison is not a proof receipt.

## Source compatibility and retained hosted routes

The default selection remains the original route. The original nine ISA/shape object profiles and wide-ISA policies are intended to retain their complete original bytes. Explicit SSE2 unroll 4 is intended to produce the same object bytes as the original default SSE2 profile. These expectations are exercised by the finite controls and were checked for the first three authors in the independent source review; this does not establish native execution of the new pipeline.

The original dispatcher is transformed only after its complete bytes match Git blob `7dc5c56e3521c1a53d939ec6eac6e3e02148cbd6`. Two original functions are retained under legacy names, and three checked wrappers add the exact new tokens.

Two hosted CLI consumers also need the new fields. `hepta/hia_cli_native.py` now reads the full 22-field namespace and forwards explicit values to the existing Python `build_verified_kernel` with strategy `simd`. The retained argparse CLI performs the same pair validation and forwarding. Their default route still passes strategy `auto`. These hosted routes are not relabeled as native compiler observations.

The checked-in HIA remains within the original ordinary compiler limits: 128 functions, 1,536 blocks and 8,192 instructions. The largest changed proof coordinator is 100 functions, 1,367 blocks and 7,732 instructions. The changed dispatcher is 89 functions and 1,477 blocks. These are source/Core structural observations, not an actual B3 construction result.

## Preserved development and UNKNOWN evidence

[ORIGINAL-EPISODES.json](ORIGINAL-EPISODES.json) separates complete retained raw evidence from observations whose complete original reports were lost.

- Three complete authoring failure JSON files are preserved unchanged. They cover a missing original module, comment-token macro substitution, and unsupported unary `not` in the existing author. Original dependencies were restored; three comments were made compatible with the original macro author and the Boolean condition was expressed as `copy == False`.
- The complete first development stderr and its exact test source are retained: **22 tests, 15 passed, 1 failure, 6 errors**, exit 1. The fixture errors involved immutable decoder input, an unavailable hosted dependency, and an incorrect expected refusal code.
- A later six-test focus run still failed one fixture because it allocated the returned query-cap size instead of the callee's original binder output arena. A following three-test run was observed to pass. Only summaries of these focused outputs survived; no complete log or before/after source-pin record is claimed.
- The final author run was observed to exit 0 after 10.249656426 seconds, producing nine checked HIA outputs with stable source pins. All complete output bytes are retained. The complete final run JSON and stdout/stderr did not survive the local reset, so they are not reconstructed here.
- The final local 23-control run, session **7341**, lost transport and its original files during executor reset. The later same-ID query returned `Unknown process id 7341`. Its result remains **UNKNOWN**: no terminal, test count, stdout/stderr, actual VM-call total, or final source stability is inferred. The original runner is retained and has not been rerun.

The new source-only workflow records the **first CI episode of this immutable candidate commit**. It runs only these 23 finite controls, with the original 512 MiB address-space and 120 CPU-second bounds plus a 120-second external wall limit and 3-second cleanup. The runner requires a detached exact GitHub commit and first run attempt, preserves complete source hashes before/after, the actual interpreted source/function calls, full test stdout/stderr and failures, and rejects process creation, native-target dynamic loading and network contact during the controls. A failed, killed or missing CI output remains a failure or an unresolved original episode. It cannot amend session 7341.

The repository's existing workflows are unchanged. Their automatic jobs, if triggered by the new commit or PR, retain their independent status and original gates. No unrelated native or performance result is inferred from this dedicated source workflow.

## Independent review boundary

The five complete files in [independent-review](independent-review/) were supplied by the independent reviewer. That review compared three author sources, their finite grammars and role sequences against exact original bytes. It found no blocker within that scope, preserved all nine old role sequences, and confirmed that the original proof syscall entry uses one fresh anonymous arena for one input request.

Its proof-author pin is `c6ca9d64076f016500139cf6d9d4fde0db4c8802`. The candidate's later `b367871f3262fcb89e2a5b2d8ff9fc6b87e39907` includes the three comment changes and the equivalent Boolean author expression described above. The old review is retained under its actual pin and is not relabeled as a complete review of the later file.

The machine-data query/projection, final native driver/report/CLI join, the checked-in generated outputs, and native execution of the entire selected chain remain outside that completed independent review.

## Inherited assumptions and unproved obligations

No hardware-ISA theorem is added. The original Safe Core source retains its caller stack and ABI assumptions; live, initialized, nonwrapping and suitably exclusive caller memory; mapping of the inspected immutable bytes and immediate nonreturning abort binding; trusted independent Core/x86/ELF models, canonical verifier and identified Z3; and the declared return/abort interpretation. It excludes concurrency, signals, hardware faults, stack exhaustion, timing, side channels and arbitrary caller safety.

The original SIMD checker additionally retains its exact stack range/return-address contract, rejects overlapping nonempty direct-copy ranges before effects, permits empty null ranges, and requires fresh CPU/OS feature state for any wide image. Its receipt does not attest to the actual host state.

All five original Safe Core unproved/assumed obligations remain:

| Obligation | Original status and boundary |
| --- | --- |
| Complete x86 hardware refinement | Unproved; the selected models and retained host semantics are trusted |
| Whole HIA language refinement | Unproved; only the finite declared Safe Core profile is admitted |
| Foreign pointer provenance and liveness | Assumed from the synchronous caller's live private allocation and stack |
| Concurrency, signals, faults and side channels | Unproved; outside the sequential return/abort/byte model |
| Execution authorization | Not granted by a mathematical validation receipt |

The report-format fixtures in the controls are neutral bytes for formatting and rejection checks. They are never a ParentAdmission, physical loaded-image observation, actual binder result, authenticated proof receipt, installed package or study result.

## Remaining actual integration

This source-only PR does not update the original installed package or its native-source manifest. The candidate still needs normal source derivation and delivery, full candidate source/package readback, the actual native object/link/proof/report chain with its original caller and owner cleanup, the relevant negative controls, and a new explicitly registered same-input/ISA/layout comparison profile.

The original 10,000 ms native proof call, 120+3-second package command limit, read-only limits and maintenance study budgets are unchanged. The study still requires its qualified parent, original 40-cell denominator, all failed/unknown costs, original owner/ECHILD chains and authenticated caller endpoints. No private heldout task was opened, no provider or model turn was added, and no hidden study result is claimed.
