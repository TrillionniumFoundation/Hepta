# Bounded journal updates for the fixed SSE2 comparison

## Observed original failure

The original source `60066e51a9b2eb1dd1107f0b167753b6d2333129` and original job `1a24211bb7d-e37d-ab2e` remain immutable. That episode stopped at its registered dispatch boundary. Its 624 new rows contain 479 complete observations, one unknown row whose proposed command 516 was never dispatched, and 144 unattempted rows. Exactly 272/417 primary rows and 207/207 legacy malloc controls have observations, for 10,059 original samples. The denominator remains 3,113, and complete economic cost remains null.

All 516 dispatched commands have physically re-read original source/request/receipt/stream files and closed original owner chains. The complete original result is SHA-256 a2d30919abeecf38f9e49b6a0d11f6a09f46a4b9e4855d7eb3635856733dae4a, 16,463,407 bytes. Separate read-only archive job 1a24230467c-e37d-acd4 read 5,629 original files, 55,148,848 unique bytes, including 2,001 projection journals. Its exact ordered journal replay equals the original result. That reader executed zero native targets and read zero package bytes; it does not replace the original failed episode.

The recorded original interval union is 536.033243568 seconds. Command categories are 215.881264709 seconds for measurement with untimed checks and observation, 35.471012254 seconds for native compilation including proof, 0.872407225 seconds for ordinary reference compilation, and 25.076633809 seconds for preparation and tool observation. These categories are nested within enclosing coverage and are not summed again. The original source did not sample individual journal writes. Startup, serialization, filesystem work, owner return, and scheduling cannot be assigned exact separate original costs from the unsampled gaps.

## Concrete repeated work

A neutral data-only control against the original 28,783-byte runner changed one current case and the mutable command tail. The original save still called the canonical serializer 3,306 times. This control failed its bounded-work assertion and its complete original stdout/stderr and source pins are preserved.

The source diff changes only projection work and its accounting. Each ordinary append now scans new entries, the explicitly active case, any explicitly marked batch cases, and the original command tail. The frozen parent only mutates the last command; receipt and runtime inventories append. Native build-failure propagation explicitly marks every changed case. The final write performs a full scan of every historical value, so its projection still converges to the complete report. Hashes and the committed sequence advance only after a successful file write.

Completed projection serialization/I/O attempts now retain actual monotonic start/end intervals. This subcost may overlap command outer intervals. The interval union does not add overlapping time twice. The final projection write and final result serialization are explicitly outside this reported projection subcost; the missing original external caller terminal and upstream costs still prevent complete economic qualification.

## Validation and boundaries

The same bounded-work assertion passes after the narrow source change. Eight targeted neutral controls passed: each declared prefix replays to the complete state, batch failure keys and denominator remain, final full reconciliation includes historical values, shrinking an original list is refused, failed writes preserve the committed prefix and dirty cases, unknown pre-dispatch rows do not fabricate a command, and measured journal intervals are not double-counted. The complete eight-test run took 0.052 seconds internally and 0.203608749 seconds in its recorded outer interval; all 28 recorded source files were unchanged across that run. No package capability, process owner, provider, native target, or study qualification was created by these tests.

The profile, original 29-file staging inventory except this runner, inputs, layout policy, order, 624/417/207 denominators, retained 2,489-row original domain, package 379b6828 identity, original owner, ELF and IFUNC validation, and all physical/full-byte checks are unchanged. The episode remains 600 seconds including preparation, with the same 60-second readback reserve and maximum 120+3 per command/cleanup and 10-second proof. No extra model or native budget is granted.

This is a new source candidate with a new full hash, not a repair of the historical result. A future observation requires a separately frozen original source/request and a newly coordinated window. Global host exclusivity has not been proved. The old failed episode, all unobserved rows, and unknown complete costs remain in the evidence.
