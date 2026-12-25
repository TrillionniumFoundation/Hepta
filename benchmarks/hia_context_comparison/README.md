# HIA direct emission and context-dependent code choices

The files in this directory are opt-in development observations. They do not
select an installed Worker or grant execution authority. The [audit](../../docs/HIA_CORE_AUDIT_20261224_ZH.md)
explains the exact source revisions for each measurement.

For a quick consistency check, run
`python -I -B benchmarks/hia_context_comparison/verify_reports.py` in this
checkout. This offline command checks summary bindings and table arithmetic.
It does not re-run compilation, SMT, native code, or the Runtime.

## Reproduce the measurements

Use a Linux x86-64 host with GCC and G++ 14.2, Rust 1.90.0, GNU ld and
CPython 3.12.16. Python dependencies are `z3-solver==4.15.4.0`,
`unicorn==2.1.4`, and `pyelftools==0.32`. Run in a clean process with no HIA
producer overrides. The measurements used the emitter at
`d4d660732de0cab17898d8c692e61d300519ed82`. For exact reproduction keep this directory
at the same path under a disposable checkout of that revision. Use separate
clean checkouts for the census. Each output directory must be new.

```sh
b=benchmarks/hia_context_comparison
out="$(mktemp -d)"
lld="$(rustc --print sysroot)/lib/rustlib/x86_64-unknown-linux-gnu/bin/rust-lld"
python -B "$b/compare.py" --output "$out/baseline"
python -B "$b/prove.py" "$out/baseline/report.json"
python -B "$b/arm_execution.py" "$lld"
python -B "$b/leaf_study.py" --output "$out/leaf"
python -B tools/qualify_hia_selfhost_machine_plans.py run --output "$out/compiler" --repetitions 7
```

All six alternatives in the second experiment use the same C indirect-call
driver, C ABI, input dependence and per-round seeds. Calls have no observable
memory effects outside the normal call stack. Each function is checked on
1,024 inputs before warmup and timing. Each sample uses 2,000,000 calls for
`add7`, 1,200,000 for `quadratic` or 100,000 for `iterate`. All arithmetic
wraps at 64 bits. Invocation order rotates in both directions. Timing excludes
the producer, the Agent, proof, linking and adoption costs. The individual
one-off build and proof observations do not share comparable cost boundaries.

The first five-way run is in [baseline.json](evidence/baseline.json).
[returns.json](evidence/returns.json) records nine Core return queries.
The two original Core programs used by the canonical and v5 arms coincide.
Only the third function is rewritten in the specialized source. Input-dependent
branches and an excessive trip count are refused. A changed final addition
produces a different result at zero.

The second run adds an explicitly supplied, fixed accumulator plan.
`leaf_study.py` builds the three pure unsigned leaves through HIA's existing
instruction encoder and ELF writer. The plan is intentionally narrow. It has
no automatic search, call, spill, memory operation or generic fallback. The
separate decoder reads the actual linked function bytes. Under the stated
register and arithmetic model it compares the resulting expressions with
both original and expanded Core using Z3. The experiment compares loaded
function bodies before and after native calls. It assumes ordinary SysV
entry, return, loader behavior and trusted fixtures. This restricted model
does not establish the semantics of general ELF, the OS or the complete ISA.

[Run 1](evidence/leaf-1.json) overlapped CPU-intensive repository checks and
is retained separately. [Run 2](evidence/leaf-2.json), [run 3](evidence/leaf-3.json)
and [run 4](evidence/leaf-4.json) were run consecutively after those checks.
Each table value in the audit pools the 72 observations per arm from runs 2–4.
All runs share one host. Results are descriptive.

## Inspect the target matrix

Use the following two clean checkouts as `MAIN` and `WORD`.

- `62649f3b05e84ef1309837de52958ca6df8fb923` was the audited main source.
- `cb9167f7ccb31016b0b93e3b73fe09821dc56a27` includes the Linux AArch64 v9 changes.

```sh
python -I -B "$b/source_census.py" "$MAIN" > "$out/sources-main.json"
python -I -B "$b/borrowed_census.py" "$MAIN" "$out/sources-main.json" > "$out/borrowed.json"
python -I -B "$b/source_census.py" "$WORD" > "$out/sources-word.json"
python -I -B "$b/borrowed_census.py" "$WORD" "$out/sources-word.json" > "$out/borrowed2.json"
python -I -B "$b/coverage.py" "$WORD" --evidence "$out"
```

The census includes every tracked `.hepta` file, including retained examples
and evidence. The first pass uses ordinary exports. The second pass only
revisits entrypoint refusals and supplies the first compatible borrowed-buffer
function with an explicit 1 MiB test extent. That selection tests emission,
never an application's intended public interface. The join checks input blobs,
canonical Core hashes and all prior object hashes. Five structured inputs
also have a separate, explicit elaboration followed by fresh primitive
verification. The original ARM emitter continues to refuse structured input.

[arm-emulated.json](evidence/arm-emulated.json) uses only the eleven portable
arithmetic fixtures, applied to two ELF targets. A freestanding LLD link and
Unicorn exercise their CPU instructions. An abort goes to an unmapped address
and fails the experiment. The harness checks stack restoration, integer
callee-saved registers, return values, bounded execution and text stability.
It does not exercise Bionic, an Android application, or a device loader.

## Runtime and Android observations

The private loopback client in `hosted_check.py` is limited to the exact
Hepta and Runtime commits at the top of that file. Consult the paired Runtime
private-local-SSH guide. Running it starts a temporary rootless SSH fixture
with a fresh identity on the current host. The three arguments select a
private workspace, the expected binary SHA-256 and a fresh alphanumeric run
name. Use Python with `-I -B`. This diagnostic expects sibling directories
`candidate` (clean Hepta), `paired` (clean Runtime) and the pinned
`build/debug/hepta-runtime` in that workspace. The included result is a
sanitized summary. No private login files or raw service state are published.

`portable_jni.py` uses the explicit Hepta source revision above. On a Linux
x86-64 build host, supply the JDK, Android SDK platform 35, NDK 28.2.13676358
and build tools 36.1.0. It generates a fixed Java interface, a tiny C JNI
adapter, a host test library, an Android arm64-v8a shared library and a demo AAR.

```sh
python -I -B "$b/portable_jni.py" "$WORD" "$out/mobile" --sdk "$ANDROID_SDK_ROOT"
```

The Android target is API 24 or later, ARM64 only. The package exports
`org.trillionnium.hia.ScalarDemo.selfCheck()` with expected result 868.
The wrapper uses Java long values to carry unsigned bit patterns. This
single-ABI development example does not provide a production installer,
LAN discovery, remote execution, permission handling or device qualification.

## Reproduce the new cross-checks

Use a clean pinned `WORD` checkout as above. The scripts here stay outside
that checkout. Their output in the evidence directory is descriptive.
The full syntax census takes several minutes. The optional compact view
regenerates text from admitted Core. It discards comments and whitespace,
writes only to stdout, and leaves the original source in place.

```sh
python -I -B "$b/short_view.py" "$WORD" --census > "$out/short-view.json"
python -I -B "$b/short_view.py" "$WORD" --view "$WORD/examples/hia_bootstrap/selfhost.hepta" > "$out/compact.hepta"
python -I -B "$b/portable_objects.py" "$WORD" --fixtures > "$out/portable-objects.json"
python -I -B "$b/linked_word_check.py" "$WORD" "$lld" > "$out/linked-word.json"
python -I -B "$b/aar_execution.py" "$WORD" > "$out/aar-execution.json"
```

To build the single-source example, save the following as `$out/add7.hepta`.

```text
hia-asm.v2 hepta.hia.program.v8 contextual
exports(add7)
fn add7(x:u64) -> (u64) effects() entry(start)
block start(*)
  seven:u64 = const 7
  answer:u64 = int.add.wrap(x,seven)
  ret(answer)
end
```

```sh
python -I -B "$b/portable_objects.py" "$WORD" --input "$out/add7.hepta" --output "$out/objects"
```

Only the intersection of the four emitters can produce a complete directory.
A profile refusal produces no new directory. Use only a complete manifest
and check the listed files. No object is linked, authorized, or sent to a
device by this tool. The scope of the two supplied-object checks
is exactly the finite [ARM64 profile](../../docs/HIA_AGENT_ARM64_OBJECT_PROOF_V1.md).
The Linux rows in this command record emitted objects only.

[The linked word experiment](evidence/linked-word.json) reads eight exact
linked A64 instruction sequences from the [emulation study](../hia_aarch64_word/observations.json).
It checks a disjoint, private, aligned stack, treats abort as terminal, and
models ordinary unaligned data memory as an array of bytes. The four queries
per program concern status and return bits, ordered data effects, preserved
integer state on normal return and path coverage. Unmodeled instructions,
exhausted budgets and changed input hashes cause rejection. The eight changed byte-order contracts
must each admit a counterexample. This narrow decoder is a development
experiment. Its ISA semantics, solver and input bindings remain assumptions.

[The sample AAR](hia-scalars-arm64.aar) and [build record](evidence/portable-jni.json)
are pinned to one another. The [CPU run](evidence/aar-execution.json) maps only
the RX segment of its packaged Android shared library plus a private RW stack.
It starts at the real JNI functions. High bits outside u8 and u32 are also
tested set to one. There is no Android OS or device claim.

### Native compiler generations

Use the admitted B3 and original passing cold report from one pinned checkout.
Build the initial Agent in a fresh private output directory. The harness then
runs a copy and each generated executable with empty PATH. Its Python process
orchestrates inputs, outputs and expected results.

```sh
(cd "$WORD" && python -E -s -B -m tools.build_hia_agent_stdio \
    --compiler "$B3" --cold-report "$COLD" --output "$out/stdio" --output-profile exec)
python -I -B "$b/stdio_chain.py" "$WORD" "$out/stdio" > "$out/stdio.json"
```

### Archived affine example

[This separate reproduction](evidence/affine.json) uses the archived input
files with the newer full schemas. It tests a case with unchanged file size
and never requests adoption. `affine_check.py` has the same private fixture
requirements as `hosted_check.py`, but uses subdirectories `word`, `word-runtime`
and `freeze-build/debug/hepta-runtime` at the newer pair of pinned revisions.
The [scalar call results](evidence/mcp-scalar-word.json) come from the Runtime
repository's own `tests/hia_scalar_call_mcp_integration.py` qualifier on that
same pair. Its raw report and call journal are represented by SHA-256 digests.

### Native coverage and modular replay

Use a clean, independent checkout at the pinned Hepta revision in `WORD`.
Keep the evidence branch outside it. The Linux x86-64 build host must have
the upstream prerequisites including GNU binutils, isolated Python with
jsonschema, an executable scratch filesystem and enough disk for the
retained guards, object generations and cold evidence. The build and its
evidence must stay on the same host, under the original paths and inodes.
Use an absolute path to the interpreter, including the venv path if applicable.
Keep `COLD`, `B3` and `b` absolute. The first two arguments in the native
entry build belong to the same successful original cold run. Use new output
directories and unset ambient HIA selectors.

```sh
for kind in flat elf exec; do
    (cd "$WORD" && "$py" -E -s -B -m tools.build_hia_agent_stdio \
        --compiler "$B3" --cold-report "$COLD" --output "$out/native-$kind" --output-profile "$kind")
done
"$py" -I -B "$b/native_census.py" "$WORD" "$out/native-flat" "$out/native-elf" "$out/native-exec" \
    > "$out/census.json"
d="$out/modular"
bash "$b/module_chain.sh" "$WORD" "$COLD" "$py" "$d"
```

[Native coverage](evidence/native-census.json) includes rejected original
inputs. [Modular generations](evidence/module-replay.json) and the
[three M3 profiles](evidence/module-composition.json) are filtered summaries
of locally retained reports. The [combined script](module_chain.sh) orders
the same commands for replay. The original runs used separate private
directories and concurrent jobs. Independently recompute the hashes in your
own run. Wall times, process identities, original custody records and raw
report hashes vary. A phase that accepts only object creation must not be
credited with invoking those objects.

The [inspection run](inspect_m3.py) uses a new private state, the original
Worker entry and the same M3 profile. [Controller preparation](controller_check.py)
selects only the missing inspection request and response from that run,
then checks 47 prior tool exchanges plus that pair through three actual
ELF schema programs. [Published results](evidence/controller.json) include
the 19 separate member digests and the digest of the call records. The
controller manifest is prepared by the observer for local testing. This
does not qualify the controller installer or publish a system release.

To replay the separate [post-cold loan object and linker qualification](evidence/core-loan.json)
with the same original 180-second owner and 3-second cleanup, invoke the pinned
script from the clean source directory.

```sh
(cd "$WORD" && "$py" -I -B tools/qualify_hia_core_loan_modules.py \
    --compiler "$B3" --cold-report "$COLD" --output "$out/post-cold-loans")
```

### Text and machine-code agreement

Use [syntax_replay.py](syntax_replay.py) with the clean checkout as the
current directory. It takes the two original native installations, then a
fresh external output filename. For [token_counts.py](token_counts.py),
install tiktoken 0.12.0 and prime a dedicated cache for `o200k_base` and
`cl100k_base`. Only the encoding files need downloading. Local source text
never goes into a model request. The reported counts refer to the canonical
representations, excluding chat templates, directions and command output.

```sh
(cd "$WORD" && "$py" -I -B "$b/syntax_replay.py" "$out/native-flat" "$out/native-elf" "$out/syntax.json")
export TIKTOKEN_CACHE_DIR="$out/tokenizer-cache"
"$py" -I -B -c 'import tiktoken; [tiktoken.get_encoding(k) for k in ("o200k_base","cl100k_base")]'
"$py" -I -B "$b/token_counts.py" "$WORD" "$out/tokens.json"
```

[Native results](evidence/native-syntax.json) include both successful and
rejected inputs. [Per-file counts](evidence/token-counts.json) have the
same order as the sorted source paths in the short-view data.

### iOS static linkage

[Device and simulator objects](ios_objects.py) reuse the pinned HIA scalar
lowerer and the original iOS Mach-O writer. The simulator slice has its own
LC_BUILD_VERSION platform. The original run used Xcode 27.3 build 27C47
and SDKs 27.3. To rebuild just the C fixtures, object files and index, then
check the published static libraries and final C harnesses on Linux, run

```sh
"$py" -I -B "$b/ios_objects.py" "$WORD" "$out/ios"
"$py" -I -B "$b/ios_check.py" "$out/ios" "$b/HIAScalars.xcframework.zip" "$b/evidence/ios" \
    > "$out/ios-replay.json"
cmp "$out/ios-replay.json" "$b/evidence/ios.json"
```

To recreate both Apple archives and link new C programs, take the generated
`ios` directory to a Mac, preserve the relative file names and use
`bash ios_package.sh SOURCE_DIR INDEX_JSON_SHA256 FRESH_DESTINATION`.
Use the verified index digest as the second argument. Recheck the new zip
and the directory with `device.bin.gz` and `simulator.bin.gz`. The
[Apple report](evidence/ios.json) records linked image, library and object
digests. Apple SDK versions, signing and packaging timestamps can vary.
The two compressed programs are inputs for instruction simulation only.
No app was signed, installed or run on a phone.

### Windows x64 integer pilot

[windows_leaves.py](windows_leaves.py) requires the pinned Core, Z3, Unicorn
and an LLD executable accepting `-flavor link`. The preselected plan uses the
rightmost input as a constant or parameter and the leftmost chain as the
accumulator. It rejects expressions outside that profile. The compiler emits
COFF records directly. LLD supplies PE and the import library. The proof
checks the integer return at the last instruction under the small decoder's
semantics, with arbitrary upper argument bits. The emulated calls also check
the stack pointer, return, selected nonvolatile registers and unchanged stack
memory. This is limited to the eleven fixed functions. There is no claim
about general exception unwinding, execution on Windows or the system loader.

```sh
"$py" -I -B "$b/windows_leaves.py" "$WORD" "$lld" "$out/windows"
cmp "$out/windows/windows.json" "$b/evidence/windows.json"
cmp "$out/windows/HIAScalars-win64.zip" "$b/HIAScalars-win64.zip"
```

[Windows observations](evidence/windows.json) include the original linker
identity. A different linker or solver version can change the report.

### Complete current native MCP package

Use a fresh Linux x86-64 build host directory and the same checkout and Python
used for the modular replay. Preserve physical inputs in place. The package
retains several GiB of guarded output and the serial admission alone can take
tens of minutes. Use an isolated interpreter with jsonschema and a usable
Linux strace. Keep every path absolute. The fixture's parent contains the
original worker-m31 directory.

```sh
set -eu
umask 077
report_digest() { sha256sum "$1" | cut -d' ' -f1; }
d="$out/modular"
pkg="$out/pack"
cd "$WORD"
"$py" -I -B "$b/package_check.py" --root "$WORD" --output "$pkg" --jobs 5 \
    --baseline "$d/module1" --baseline-sha256 "$(report_digest "$d/module1/chain.json")" \
    --generations "$d/bool1" --generations-sha256 "$(report_digest "$d/bool1/chain.json")" \
    --object "$d/w64ob" --object-sha256 "$(report_digest "$d/w64ob/report.json")" \
    --packer "$d/packslot1" --packer-sha256 "$(report_digest "$d/packslot1/report.json")"
inputs=$(report_digest "$pkg/inputs.json")
package=$(report_digest "$pkg/package/package.json")
"$py" -I -B "$b/package_admission_check.py" "$pkg" "$package" "$inputs" "$out/admit"
"$py" -I -B "$b/service_discovery.py" "$pkg/package" "$out/admit/admitted.json" \
    "$(report_digest "$out/admit/admitted.json")" "$d/fixture" \
    "$(report_digest "$d/fixture/fixture.json")" "$out/local-service"
```

The [package](evidence/original-package.json) and [separate reader](evidence/package-readmission.json)
refer to the original build. Their status is scoped to assembly. The subsequent
[service check](evidence/discovery.json) tests startup, negotiation, listing
and private empty history. A new process checks twelve deliberately incomplete
arguments by request ID. The service and audit ELF run in this probe. No valid
HIA request, remote connection, job execution or system installation is requested.
Its original positive check was also run against the [first receipt](evidence/discovery-original.json).
The individual traces include local paths and process details and stay on the host.
New traces need not have identical digests.

The following optional read-only experiments use CPython with sys.monitoring
and Linux process counters. Context and evidence-tree times overlap. Logical
read counts include cache hits. The first two programs use the original
admission code for single roles. The third repeats these admissions from
fresh processes, checks full origin records, reconstructs each product and
compares all bytes. It does not replace the serial physical checks or rerun
the packers.

```sh
"$py" -I -B "$b/admission_cost.py" "$pkg/inputs.json" "$inputs" "$out/cost" 0
"$py" -I -B "$b/admission_schedule.py" "$pkg/inputs.json" "$inputs" "$out/four"
"$py" -I -B "$b/admission_all.py" "$pkg/inputs.json" "$inputs" "$pkg/package" \
    "$package" "$out/all" 4
```

[One role](evidence/admission-cost.json), [four roles](evidence/admission-schedule.json)
and [all roles](evidence/parallel-modules.json) describe different experiments.

### Explicit machine choices using an existing MCP installation

[agent_pair.py](agent_pair.py) includes a transport-independent exercise for
the legacy 11-tool catalog. Supply a function that invokes an authenticated
tool and returns its decoded HIA response. Begin with a fresh application
request key for each example. Preserve it on recovery. Wait for the original
request to complete when the runtime returns accepted. The function checks
a known catalog before importing the normalized v1 representation. It restores
neither slots nor state and never calls adoption. Do not change the catalog
pin to make a different installation appear eligible. Test that installation's
own contract. Configure Python with -I -B and load the script from its absolute
path in a clean process.

An adapter can call `exercise(call, checkout, run_key, depth=0)` or use
`depth=48`. The result includes a digest of measurements. If retaining the
records, fetch the referenced measurements with hia_read until the cursor is
null. Pass the concatenated bytes and summary to `check_measurements` and
retain its return value under `outputs`. The published summaries omit handle
IDs and transport details. Their 32 logical requests per example count
neither polling, extra catalog searches nor subsequent pagination. Original
request parameters were compared with this recipe. These counts do not
measure end-to-end costs.

To reproduce the native side independently on a matching Linux x86-64 host
with GNU ld, run the commands below. They only build and execute the two
fixed arithmetic examples and the fixed layout series. They compare the
locally built objects and libraries to the observed hashes. Different
linkers may lay out the libraries differently.

```sh
"$py" -I -B "$b/agent_pair.py" "$WORD" "$b/evidence/agent-pair.json"
"$py" -I -B "$b/agent_pair.py" "$WORD" "$b/evidence/agent-poly48.json"
"$py" -I -B "$b/agent_depths.py" "$WORD" | cmp - "$b/evidence/layout-depths.json"
```

The degree 48 example was deliberately selected after the eight local
comparisons. It illustrates a page boundary. It is not an estimate of the
expected improvement on future workloads. Only file size was optimized.

### Time-limited proofs and diagnostic runs

From the clean checkout, run the original qualifications with the pinned
Lean toolchain. Keep individual exit statuses. A failed gate must remain a
failure even if the diagnostic runs are successful.

```sh
cd "$WORD"
mkdir -m 700 "$out/gates"
for name in linear_callee_memory_events branch_callee_memory_events nested_memory_events call_return_composition; do
    if "$py" -I -B "tools/qualify_hia_$name.py" --lean "$lean" \
        --expected-head "$(git rev-parse HEAD)" --output-directory "$out/gates/$name"; then
        printf '%s passed\n' "$name"
    else
        printf '%s held\n' "$name"
    fi
done
"$py" -I -B "$b/proof_results.py" "$WORD" "$out/gates" "$out/timed.json"
```

The two diagnostic commands below only apply to the three original
first-case deadline failures in [the first environment](evidence/timed-proofs.json).
They require the original complete source and its recorded hash. They use
a 64 MiB stack and separate limits on a positive case only. The first reruns
with asynchronous elaboration disabled. The other enables six threads.
Neither supplies a release verdict.

```sh
"$py" -I -B "$b/witness_diagnostic.py" "$WORD" "$lean" "$out/gates" "$out/serial"
"$py" -I -B "$b/witness_parallel.py" "$WORD" "$lean" "$out/gates" "$out/threaded"
```

A [second Linux x86-64 run](evidence/timed-proofs-second.json) passed all
four original qualifications under their unchanged budgets. The three
case-zero witness hashes match across hosts. The second run checked all
nine positive event cases and 85 refusal controls. Keep the first host's
timed failures visible when evaluating portability.

### Integer rewrite and native controls

[polynomial_rewrite.py](polynomial_rewrite.py) constructs both sources from
integer polynomial division. It checks the identity over integers before
reducing coefficients modulo 256. The scope is the fixed pure byte-return
contract. It does not assume a general rewrite preserves execution costs.
[Observed checks](evidence/rewrite.json) bind a separate server-side
finite-domain comparison to the two canonical builds. The full private
evaluation record was read over fifteen pages and checked against its
recorded hash. The summary omits request handles and private server paths.

The first diagnostic set used [eight arms](polynomial_bench.py). The second
added [four more](polynomial_leaf.py), including a direct leaf implementation
and the even/odd evaluation order for each language. On an x86-64 Linux host
with pyelftools, GNU binutils, g++, gcc and rustc installed, run

```sh
"$py" -I -B "$b/polynomial_rewrite.py" "$WORD"
for seed in 4701 4702 4703; do
    "$py" -I -B "$b/polynomial_bench.py" "$WORD" "$out/poly-$seed" "$seed" > "$out/poly-$seed.json"
done
for seed in 4721 4722 4723; do
    "$py" -I -B "$b/polynomial_leaf.py" "$WORD" "$out/poly-$seed" "$seed" > "$out/poly-$seed.json"
done
```

The table uses only the second group. The experimental leaf path requires the
specified fixed Core, a limited instruction vocabulary and two explicit
register schedules. It checks the polynomial projection of both function
bodies and refuses deliberately changed coefficients. These checks concern
the function bodies. The experiment has no authority to update production
slots. [verify_reports.py](verify_reports.py) recomputes the medians, balanced
positions and all dependent-call final values from the retained measurements.

### AArch64 word operations on Apple silicon

Build a separate transfer directory with the pinned Hepta source and LLD
used in the linked instruction study. Retain the printed index digest.

```sh
"$py" -I -B "$b/apple_word_pack.py" "$WORD" "$lld" "$out/word-test"
```

Copy this fresh directory to an Apple silicon Mac. With Xcode command line
tools and Python available, use the digest recorded on the producer.

```sh
cd "$apple_copy"
python3 -I -B run_apple_word.py "$index_sha256"
```

The [observer](run_apple_word.py) requires a clean directory and checks the
transferred inputs. Each Mach-O object contains the same linked AArch64 text
as the corresponding Linux test image. The test callback uses longjmp at
the original trap observation address, outside that text. The C harness
compares the loaded bytes, symbol distances, returned values or trap status
and resulting memory. The same eight cases and 16,368 vectors as the
emulator were checked on [macOS arm64](evidence/apple-hardware.json).
This does not observe the actual abort handler or a Linux loader.

## Generation 3 with native Core and private JSON Core

The private qualification used Hepta `cb9167f`, Runtime `a49934a` and the
`module-built-classic-v9-generational-native-json-core-object-development-v1`
profile. It uses the same disposable local transport as the other Rust MCP
checks. The installed worker and manifest must come from the independent
installation and local Worker steps. Use the profile-specific instructions in
[the v9 experiment](../../experiments/hia_compiler_modules_v9_worker/README.md).
Retain the original 600 second context limits. Compare its two objects with
the independently qualified files and use the original operator-supplied pins.
Never copy a retained worker state directory into a live installation.

After a successful run, generate a summary from its original private output
directory. The published JSON is an example of the fields retained. Counts
exclude controller process management. Replays return the earlier receipt.
This profile admits object generation only. It does not execute either output.

```sh
python -I -B "$b/mcp_m3_summary.py" "$private_result"
python -I -B "$b/evidence_controls.py"
```

The latter command runs in-memory consistency tests. It checks unchanged data
before and after 32 single-field mutations. The offline verifier does not
recreate a private run from a summary.

## Android ARM64 test application

The packaged APK is an offline, test-only consumer of the same AAR. It contains
a single activity and requests no permissions. A run checks the original 868
results with JNI and displays the page size, API level and process bitness.
The package has not been installed or tested on Android. Its two builds used
JDK 21, SDK platform 35 and Build Tools 36.1.0 on Linux x86-64.

```sh
python -I -B "$b/android_check_apk.py" "$ANDROID_SDK_ROOT" \
  "$b/hia-scalars-arm64.aar" "$b/ScalarCheck.java" "$out/new-android-check"
```

The script creates an isolated temporary key for each build. The key is
discarded. Compare the aligned unsigned SHA-256, manifest, DEX and native
library in the two JSON files. Signed hashes differ. The retained APK matches
the first report. It is not an update for any existing app. Use an authorized
clean test device or disposable emulator with no package of the same name.
A test-only APK requires the Android test installer option. In an independent
device test, run once at launch, again in the same process and after a cold
restart. Record the ABI, page size, SDK and actual result per run. Verify
4 KiB and 16 KiB systems separately. An ARM64 translation layer on a different
CPU is a separate result from native ARM64. No device action is performed by
the build script.

### Direct read-only calls, original bytes and hosted imports

The independent source pair is [Hepta 31ee3bf](https://github.com/TrillionniumFoundation/Hepta/commit/31ee3bf8893e77efc850dc32b4e14b85afbb7fac)
and [Runtime 09a1ec1](https://github.com/TrillionniumFoundation/hepta-runtime/commit/09a1ec15001c5caf8fa30eefa3f2f305df301736).
The evidence checkout retains the previous Hepta sources so the 391 original
inputs can be rechecked. Prepare separate clean, non-root Linux x86-64 source
trees for the old Hepta in `WORD`, the new one in `READONLY`, and its paired
Runtime in `RUNTIME_NEW`. Keep all output directories outside these trees.

The [original failures](evidence/native-compat.json) are replayed through the
unchanged native entry. The importer verifies the original program, preserves
its public scalar set, creates explicit Core inputs and records a separate
identity for each. The [shadow build](evidence/shared-generation.json) starts
from the older compiler. It produces three equal new generations and rebuilds
the exact old compiler. The [independent cold build](evidence/shared-cold.json)
starts from the new pinned tree under the original 180 s / 3 s budgets.
Its 5,173 internal checks cover a different scope from the language-only count
in the audit. Preserve the full cold records locally.

Keep the native profiles from the earlier section in `$out/native-{flat,elf,exec}`.
Use `B3` from that cold run. Build the same three profiles under `$fresh` with
`READONLY`, `NEW_COLD` and `NEW_B3` from one new cold run. Use absolute paths,
fresh directories, a clean environment and an isolated interpreter with Z3.

```sh
"$py" -I -B "$b/native_compat.py" "$WORD" "$b/evidence/native-census.json" \
    "$out/native-flat/hia-native" "$out/native-elf/hia-native" "$B3" > "$out/compat.json"
cmp "$out/compat.json" "$b/evidence/native-compat.json"
"$py" -I -B "$b/shared_call_trial.py" "$WORD" "$B3" "$out/trial"
cmp "$out/trial/candidate.hepta" "$READONLY/examples/hia_bootstrap/selfhost.hepta"
cmp "$out/trial/C3" "$NEW_B3"
mkdir "$out/regress"
"$py" -I -B "$b/shared_call_regression.py" "$WORD" "$out/trial/C3" "$out/regress"
"$py" -I -B "$b/shared_call_guards.py" "$READONLY"
"$py" -I -B "$b/shared_call_cases.py" "$WORD" "$out/trial/C3" \
    "$b/evidence/native-census.json" "$out/compat.json" "$out/new-objects"
"$py" -I -B "$b/shared_call_execution.py" "$WORD" "$out/new-objects" > "$out/executed.json"
for kind in flat elf exec; do
    (cd "$READONLY" && "$py" -E -s -B -m tools.build_hia_agent_stdio \
        --compiler "$NEW_B3" --cold-report "$NEW_COLD" --output "$fresh/$kind" --output-profile "$kind")
done
sed 's/cb9167f7ccb31016b0b93e3b73fe09821dc56a27/31ee3bf8893e77efc850dc32b4e14b85afbb7fac/;s/b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96/cc1db1d9129abef63c5e5690f4f8edd1e2e2cc3fd74df5c0b037ad9df59c2638/' \
    "$b/native_census.py" > "$fresh/native_census.py"
"$py" -I -B "$fresh/native_census.py" "$READONLY" "$fresh/flat" "$fresh/elf" "$fresh/exec" \
    > "$fresh/raw.json"
"$py" -I -B "$b/import_execution.py" "$READONLY" "$fresh/elf/hia-native" "$out/compat.json" \
    "$fresh/imported" > "$fresh/import-execution.json"
"$py" -I -B "$b/import_loop_cost.py" "$READONLY"
"$py" -I -B "$RUNTIME_NEW/scripts/check_hia_source_pair.py" \
    --hepta-root "$READONLY" --observe-default-worker
```

These are frozen-case drivers. Use the published input manifests with the
stipulated identical artifacts. Cold reports contain unique run identifiers,
so a fresh cold report digest differs. For independent reruns keep the new
manifest and its dependent reports together. Resolve any differences before
using a new baseline. The [raw CLI results](evidence/shared-raw.json) reflect
353 successes among 391 inputs, with the compiler source itself updated.
The [controlled comparison](evidence/shared-census.json) uses the older
inputs, including the older compiler source and explicit hosted imports. Do
not count the 27 conversions as direct CLI successes.

[Original Core comparisons](evidence/import-execution.json) cover 43 exports.
The harness distinguishes normal returns, reference traps, and two inputs
whose reference execution exceeded the unmodified VM step limit. It does
not send those two inputs to the native runner. [The step check](evidence/import-loop.json)
is limited to the pinned CFG, interpreter and successful allocation.
The [guard model](evidence/shared-guards.json) extracts two local predicates,
with consistent type lookup, resolved callee, live same-root resources and
active tracking assumed for the pair. It does not establish the premises.

The [sealed replay](evidence/sealed-replay.json) uses the exact Linux object
and final image digests from both earlier executions. Point to their original
object directories. Each file is relinked and its exported offsets and allocator
relocations are recomputed. The replay checks the full original call transcript,
then invokes only the normal cases on fresh sealed images. The isolated trap
outcomes and the two reference stops remain separate. The loaded checks hold
on the measurement host at inspection time. They do not establish semantic
preservation of each instruction or constrain external libraries.

```sh
"$py" -I -B "$b/sealed_replay.py" "$READONLY" \
    "$b/evidence/shared-execution.json" "$b/evidence/import-execution.json" \
    "$b/shared_call_execution.py" "$b/import_execution.py" \
    "$out/new-objects" "$fresh/imported" > "$fresh/rx-observed.json"
```

The two repos and all scripts are frozen independently. The [pair check](evidence/shared-pair.json)
does not authorize activation. The separate [integration run](evidence/shared-mcp.json)
uses the Runtime repository's [scalar MCP protocol](https://github.com/TrillionniumFoundation/hepta-runtime/blob/09a1ec15001c5caf8fa30eefa3f2f305df301736/docs/SCALAR_CALL_MCP_QUALIFICATION.md),
the private loopback profile in a disposable workspace, the full locally
available driver ancestry and a new locked offline build. It tests the
ordinary Worker with an explicit scalar-call execution selection. Re-observe
the [selected manifest](evidence/shared-scalar-profile.json) independently
from the clean new Hepta root with `python -B -E -s -m hepta.hia_agent_worker
--scalar-call-execution-profile scalar-call-loaded-execution-v1 --installation-manifest`.
The profile binds the default implementation and Worker to the selected mode.
The verifier computes this identity separately and rejects substitution of
the default backend digest. It does not turn the standalone compiler into the active
Runtime backend. Keep raw process logs, ephemeral identities, service records
and the call journal in the private qualification workspace.
