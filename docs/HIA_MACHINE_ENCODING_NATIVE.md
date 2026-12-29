# Explicit HIA machine instruction bytes

The selected implementation emits x86-64 instruction bytes in HIA. It is a
bounded component of the direct backend. Public operand admission, mutable
Code state, Core lowering, ELF writing and publication retain hosted owners.

## Selection

An ordinary hepta.hia_machine_x64.Code construction selects the trusted local
image named by HEPTA_HIA_MACHINE_ENCODING_MANIFEST. An absent or empty selector
keeps the reference implementation. A nonempty invalid selection fails without
falling back. Existing Code subclasses retain their virtual instruction methods.

The adapter binds the package-owned machine_encoding.hepta on every selection,
including cache hits. Installed execution has no checkout fallback. Image pages
become read/execute and every invocation has private buffers. The direct backend
captures one selection, including no selection, for the entire emit operation.
Its implementation identity includes the adapter, HIA source and actual image;
environment changes during a foreign hook cannot switch that captured owner.

## Pinning an ordinary native object build

An operator with a trusted encoder bundle can pass an absolute manifest path
and its independently trusted, lowercase SHA256 to either ordinary CLI parser.

```sh
hia build input.core.json -o result.o --backend native \
    --encoding-manifest "$absolute_manifest" --encoding-manifest-sha256 "$trusted_sha256"
```

The corresponding `build_core` keywords are `encoding_manifest` (absolute
string) and `encoding_manifest_sha256`. This selection accepts an ordinary
x86-64 GNU/Linux object only. The HIA CLI parser selector may be present.
Keep other HIA manifest selectors unset. The pinned route rejects additional
producer scopes, shared linkage, foreign exports, machine plans and SIMD
options. Omitting both flags preserves existing selection behavior.

The build maps the admitted image once. The same owner performs the original
emission and independent re-emission. The product rechecks the manifest,
packaged source and image around no-replace publication. The direct build
receipt adds `machine_encoding` with five identity fields and `encoding_calls`
with per-command counts for both emissions. The pin binds trusted input
bytes. Execution, optimization and checked Worker releases retain their
separate authorization and verification requirements.

## Ownership

| Responsibility | Owner |
| --- | --- |
| REX, opcode, ModRM, SIB, instruction fields, NOP alignment and rel32 bytes used by public instruction methods | HIA |
| Numeric ABI admission before output/workspace writes | HIA |
| Public register/condition names, argument types and runtime exception objects | Host adapter |
| Foreign scratch-map reads, option truth observations and virtual method binding | Host adapter |
| Mutable bytearray capacity, labels, fixups and relocation containers | Retained Code state |
| Core lowering, stack layout, ELF object writer, linkage and publication | Existing backend |
| Custom subclasses and direct calls to retained private helpers | Existing extension domain |
| Manifest access, immutable mapping and operating-system effects | Foreign runtime |

The ALU packet carries separate opcode-width and immediate-width observations.
Foreign option objects can change truth values between the original three
observations. Those observations, the intervening signed-byte refusal and binding
emit before the last truth observation remain ordered. On the branch where a
signed byte cannot exist, the runtime's original failure primitive supplies its
exact exception. Every admitted instruction byte is produced by HIA.

## Private ABI and unchanged limits

HIAX6402 is eight little-endian u64 words: magic, command, two register indices,
value, auxiliary, mode and offset/width observation. The original 37 commands
remain the instruction dispatcher's allowlist. Packet 38 encodes a 64-bit
`BSWAP` for word lowering. Only the register word (0 through 15) may be
nonzero after the command. The ordinary direct producer uses register 0 for
big-endian loads and 1 for big-endian stores. The separate HIA Core lowering
policy retains its original two literal forms. Existing bundles must be rebuilt
because both the assembly source and the emitted encoder image have changed.
Input is exactly 64 bytes, output at least 80 bytes and workspace at least
8 bytes. Success returns zero and writes a count followed by at most 63 bytes;
the remaining output is unchanged. ABI refusal is 0xfffffffd before any output
or workspace write. The Code image limit remains exactly 64 MiB.

The HIA source has 14 functions, 122 blocks, 587 operations, at most 23 blocks
in a function and 201 SSA slots in a function. Its 860 lines and 32,383 bytes
fit the original compiler limits. No caller or cold deadline was increased.

## Build and qualify

Use a completed cold report for the current complete source contract:

    python -B tools/build_hia_machine_encoding.py \
      --compiler /absolute/current-cold/B3.image.bin \
      --cold-report /absolute/current-cold.json \
      --output /absolute/new-encoding-bundle

    python -B tools/qualify_hia_machine_encoding_native_callers.py \
      --cold-report /absolute/current-cold.json \
      --evidence /absolute/new-encoding-caller-evidence

The builder checks all eleven cold conditions, all three generation hashes
and the current complete source manifest before creating output. The separate
--development-manifest mode is development only. The caller gate requires all
loaded unique tests to execute and rejects failures, errors, skips, expected
failures and unexpected successes.

### Optional native source builder

Supply both `--source-builder-manifest /absolute/builder/build.json` and
`--source-builder-manifest-sha256 "$trusted_builder_sha256"` to either
cold command above to compile the original machine encoding assembly using
a sealed local `hia-source-build` executable. The corresponding Python
keywords are `source_builder_manifest` and `source_builder_manifest_sha256`.
The builder must match the full cold report, compiler and source contract.
A development manifest cannot select this route.

One native subprocess runs with empty PATH, a 20 second timeout and a
1 MiB limit each on source and result. The driver verifies the echoed
source, image extent, full source identity and builder inputs. The new
build.v2 record identifies this transport. The runtime manifest and its
machine-encoding-native.v2 schema remain unchanged. The driver retains
hosted admission, receipt handling and publication. Omitting the two
options preserves the original build. Failed native selections have no
Python compile fallback.

## Actual development observations

The reused compiler is SHA-256
0e09ccca227d8f8ed7e7fa37111d2c44e1329517b19763bd9f280d00135591c8.
It originated in an older desktop cold run whose complete outcome remains HOLD.
Historical HIA source for the original 37 commands:
9d7de302acb40d62ec03ba886eb9bd1b2ded495eaf585cc1af2070d3f301f712.
Development image:
e482bf718f0ec87a0e0ab71a29ca28ae1fcfc2db8ad5c54576600f6ebd70d657.

| Control | Observed result |
| --- | --- |
| Independent Core interpretation | 159 complete Code comparisons, 194 entry packets, all 37 commands matched |
| Native image before product integration | 159 comparisons and original 51 tests passed |
| First foreign ALU candidate | Five mismatches retained |
| Ordered second foreign candidate | Four matched; one exception-text mismatch retained |
| Runtime exception correction | All five matched |
| Raw ABI guards | 34 controls passed |
| Nonzero alignment | All 256 offset/boundary combinations matched |
| Stateful scratch-register reads | Six controls matched |
| Actual 64 MiB partial-write boundary | Five full byte/container/error comparisons matched; both byte streams retained |
| Product selection | All 9 component tests and all 51 unchanged callers passed in 22.037 seconds |
| Actual installed wheel | Isolated Python without site, empty PATH/PYTHONPATH, authoring imports forbidden, old instruction encoding forbidden; source drift/missing-resource controls passed |

The product run used ordinary Code construction and existing imported aliases;
it did not replace caller methods, assertions, IDs or imported Code aliases.
Retained instruction encoder entries and all five unittest anomaly categories
were zero. Complete records are under experiments/hia_machine_encoding_next_20261111.
The product-callers-r1-preservation archive contains 840 regular members and
33,126,114 decoded bytes, all independently replayed with modes.

Two initial control publications differed from local execution only by one
additional terminal blank line. Both canonical versions and exact executed
bytes are retained; no selected rerun replaced an earlier result.

These observations do not qualify the final combined-source cold run, a complete
backend, default activation or removal of supported hosted owners.

## Checked scalar release

A Linux x86-64 Worker can use the HIA byte encoder with the independent
scalar-call checker. Supply the administrator's reviewed manifest and digest
with the existing execution selection on every invocation.

```sh
python -B -m hepta.hia_agent_worker \
  --scalar-call-execution-profile scalar-call-loaded-execution-v1 \
  --scalar-call-encoding-manifest /absolute/new-encoding-bundle/manifest.json \
  --scalar-call-encoding-manifest-sha256 "$REVIEWED_MANIFEST_SHA256" \
  --installation-manifest
```

Use the resulting Worker, backend and catalog pins on the corresponding
request invocation. The backend profile exposes machine_encoding with the
manifest, source, compiler and image SHA256 values. The service rechecks the
selected files on installation identity reads. Other producers, helper
bundles and ambient manifest selectors remain excluded. The selection grants
no tool-level authority. Without the two encoding fields the existing
scalar-call profile still uses the reference encoder.

The selected-caller qualifier runs the original checked-release cases under
this encoder with retained instruction methods forbidden. It also checks the
Worker identity, wrong or incomplete selections, file drift and source mismatch.
Each disposable child independently proves the supplied object and shared
image and observes loaded bytes. The scope is unchanged from
[checked release](HIA_CHECKED_RELEASE.md) for scalar calls.

### Current-source release integration gate

The Core CI also composes the current-cold encoder, native installer and native
selector in one release gate. It publishes two immutable packages in a fresh
private directory, activates the reference profile, activates the encoder and
rolls back. Each selection runs both original scalar-call cases through new
Worker processes, including replay, independent native proof, evaluation,
adoption, lease reopening and rejection after release. The emitted image must
match in all three stages; the selected backend identity must change and then
return to its original value. Invalid package bytes and stale selections must
leave the release state unchanged. All six case reports and native command
streams are retained, including failures.

```sh
python -B tools/qualify_hia_machine_encoding_release.py \
  --compiler /absolute/current-cold/B3.image.bin \
  --cold-report /absolute/current-cold.json \
  --expected-head "$reviewed_full_commit" --include-borrowed \
  --output /absolute/new-encoder-release-evidence
```

Use a clean matching checkout for `--expected-head`. The optional pinned
source-builder pair is accepted by this command and passed to all three
builders. An explicit selection now runs both release packers through HIA.
The verifier reopens the original encoder and installer batches and checks
all seven installer commands and nine selector commands before installation
and again after rollback. It checks sealed execution, original sources,
emitted images, framing and final executable bytes against the selected
builder and the independently pinned packer profiles. Only a successful
pair of readbacks adds `native_build_readback` to the release report.
The default unselected construction keeps its own path. Both paths check
the three build record digests again at completion.

With `--include-borrowed`, the selected encoder also runs the single-word
and two-region profiles. Each uses a separate Worker, proof replay, lease
reopen after rollback and rejection after release. This adds 54 requests
and 100 solver checks per qualification. It does not authorize execution
of a multi-function compiler. Output must be outside the checkout and
must not already exist.
This gate qualifies the source-bound encoder package and the current checkout's
Worker; the separate component caller gate covers isolated wheel installation.
The host retains the qualification supervisor, profile routing and Worker
transport. Existing system services, defaults and release roots are untouched.

To run the same encoder through separate Worker processes, use
`tools/qualify_hia_agent_scalar_call_execution.py --transport worker` with
the two encoding flags above, a fresh `--output` directory and either
`--case repeated` or `--case depth4`. These cases compare each program with
itself, require the explicit equivalence proof, replay the original requests
and invoke a recovered lease with fresh proof queries. The selected-caller
suite separately tests changed Core and rejection of a false equivalence.
