# Checked eight-byte emission candidate

This independent candidate is based on Hepta `352d4edc034859c31fc18eb33c47b36e7d79ee65`. It changes the HIA compiler authoring source and its generated `selfhost.hepta`. It is a component candidate; the ordinary release source authorities and complete cold qualification still need to be integrated and run.

## Change and semantic boundary

`emit8` calls `emit_bytes` with an eight-byte value. Inside the existing phase-2 full-capacity guard, the candidate uses the already supported `word_store` operation. This replaces eight byte stores and their loop with one checked little-endian 64-bit store. The four-byte path, scan phase, layout phase, cursor update, and short-capacity fallback are unchanged. The fallback still performs each original prefix write and cursor update before a capacity trap.

The generated Core has the same 127 functions and function-name mapping. Only `f45` (`emit_bytes`) changes; the other 126 complete function documents are byte-for-byte equal after canonical serialization. No private-header helper, driver, archive selector, resource budget, or acceptance rule changes.

## Actual validation

The original generator was first run unchanged and reproduced the checked-in 477114-byte HIA source exactly. The candidate HIA source is 477501 bytes. Three hosted semantic test methods cover 722 parameterized cases. The first harness attempt failed because its environment omitted the existing `byte` primitive; the harness was corrected without changing the candidate. These tests are finite controls, not a formal proof.

For a local bounded native component experiment, the original 650214-byte B3 component from run `49869637611` was used as an experimental seed. That complete cold run remains a failure. The original, unchanged `hia_selfhost_child.py` loaded each image in a separate Python process with its existing CPU, address-space, stack, output and workspace limits. No installed entry or complete cold owner was invoked.

All four initial native checks passed: original source reproduced original B3; original B3 compiled the candidate; the candidate compiled itself to identical bytes; and the candidate compiled the original source to the exact original B3 bytes. The candidate image is 650904 bytes. All 18 native calls completed successfully without retries; the full 1 MiB output buffers, including unused tails, matched the expected baseline or candidate bytes.

Seven alternating-order pairs compiled the same complete 127-function original source. Median native time was 619313534 ns for the baseline and 590715716 ns for the candidate, a 4.62% decrease on this machine and workload. All individual observations are retained in `RESULT.json`. This small local comparison does not establish a complete cold-build speedup, a gain across workloads, or a gain over another language.

## Original hot-path attribution

The data reader mapped all 13763 completely recorded original op5 calls and checked every argv against the actual request bytes. The 17 calls taking at least one second were 10 assembly calls, 4 VM calls, and 3 observer calls. Of 1203 outputs at least 1 MiB, 1193 were from the observer, 9 from assembly, and 1 from a generated observer. The observer emits full source/output/workspace buffers, so these sizes must not be presented as final machine-code sizes. Elapsed call sums overlap across workers and are not wall time.

The original recipe binds the `assembly` alias to derived role 53 (`qualification_assembly`), not directly to bootstrap role 4. Its syntax, admission and JSON canonical modules remain separate work. This candidate targets the direct compiler's existing emission loop; no sampled per-function profile or attribution of the assembly delays to `emit_bytes` is claimed.

## Remaining integration

Refresh the ordinary source authorities and generated artifacts for the integrated source, preserve the original limits, and run the complete qualification. Component fixed-point equality does not close the complete Core, cold, installed, Agent or cross-platform gates.
