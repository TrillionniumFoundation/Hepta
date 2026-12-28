# Native construction of continuation bundles

Use the paired source-builder manifest and SHA256 options on
`tools/build_hia_native_continuation.py` to select the v3 builder. The existing
family and transport choices are unchanged. Execution observation supports the
process and in-process forms. Core lowering, the module emitter, the byte
wrapper and the machine object writer require the in-process form.

## What runs in HIA

The selected build compiles the complete admitted policy package, both
original packers, the continuation policy, the existing streaming digest
kernel and the new command. HIA produces the aggregate header from checked
member lengths and the reviewed ABI tables. The two existing bounded packer
invocations retain their guard process and limits. HIA hashes the packed image,
compiler, policy and source resources, then emits the exact transport manifest.
The host checks every native digest and independently verifies the header,
image identity, manifest grammar and file custody. It still moves bytes, runs
the guard process, writes the outer build record, and handles diagnostics and
verified hard-link publication. No production service or selector is activated.

The common packer verifier now checks the actual unused bytes in each output
against the required 0xa5 fill. This also protects the default build. Both
product paths use the same packer invocation and verifier. The scan uses the
existing bounded output without another full-size copy. It retains the
64 MiB aggregate limit, 1 MiB image limit, 512 MiB address-space limit,
10-second CPU limit and 20-second wall limit. The selected release also checks
each emitted executable against an original independently measured image.

## Evidence

The complete reference was built at tree
`38e93c9e3844562ed2745bc463059d85dc7302a6`. The final product tree
`98ff37076df354d70595864f57d13b25ff9f0cc1` passed all 11 cold checks in
77.359 seconds. All five aggregate packets, six transport images, six runtime
manifests, nested policy tables and original packer kernels matched the
reference. Both fresh routes used the selected source builder. A fresh
default build was also compared for both observation transports.

The acceptance combines 87 regressions with 39 original continuation tests.
Two additional wheel checks pass the exact selected CLI manifest paths into
the original installed tests. Both builds and both executions succeeded.
Two unchanged no-child callers then used four selected in-process families
with positive native invocation, call and handoff counts in each family.
The five independently observed API builds ran 548 sealed children and six
bounded packer guards. They performed 61 in-process HIA stream digests.
The observer refused hosted compilation, hosted packet framing and runtime
manifest serialization. The owner tests retain their original policy checks,
including descriptor lifetimes, refusal and cancellation.

A further 284 direct command checks cover every length position and every
manifest digest input. The 71 rejection cases include 43 pre-output failures,
altered source and compiler images, rewritten guard receipts, corrupt tails,
modified payloads, timeouts, competing publication and late custody changes.
The 2111 starts in the latter tests include the guarded packer invocations.
The release root remains unpublished on failure. An independently completed
policy package can remain as a separate nested artifact and diagnostic input.

## Earlier attempts

On the initial draft, changing a byte in the guard tail and updating the
reported full-buffer digest was accepted. The missing host-side tail check
was added and the same case now fails on both transports. A separate test
changes an executable byte and updates the digest. New tests also cover
exactly full output and corruption at the beginning, middle and end of the
tail. Two initial disk-backed consumer trials reached the original 20-second
packer limit. In the final run the guard-heavy test outputs used private
temporary storage and the same limit. An initial concurrent negative run
requested a cross-family fixture before it existed. The complete run was
restarted with all selected CLI outputs available. No incomplete attempt
counts toward the final result.

## Reproduction

From a Linux x86-64 checkout including the native filter observer, set
`SEED` to the reviewed raw M3 compiler and `CHECK_PYTHON` to the offline
solver and wheel packaging interpreter. Run
`bash experiments/hia_native_continuation_build/run.sh` with several GiB
free in a private executable temporary filesystem. Optional `PACK_TMPDIR`
selects an existing directory for disposable guard tests. Optional
`QUALIFICATION_DIR` selects an absent directory for the four-family caller
evidence. Both affect only the location of test evidence. Local raw logs
and generated compiler files are excluded from this report.
