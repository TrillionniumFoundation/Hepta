# Bounded paired original phase diagnosis: #1844 vs first #1888
Exact old #1844 head85436eefdde44fa54220a1235ea49734c423e8c4 was cold PASS.
Exact #1888 head93b90a8ec31ecfa0c1a95a1e2ff2e584f5b00ede first original
cold ended FAIL, -9, 31/38 completed phase receipts. That failure remains
unchanged. This diagnostic is not a matching-current cold qualification.

Original historical completed CLI-original and scalar-casts-modified phase
requests were independently admitted by their unchanged original worker
protocol, each using the exact old/current source export, source manifest
digest, compiler, reference, observer, modified and sample/source bytes.
No successful outer current report was fabricated/passed to a worker. The
only changed request field was a fresh private output directory; original
worker, archive and process owner source bytes identical. Original caps,
fresh subprocesses, per-native limits, 180+3 overall owner; no fallback,
deadline relaxation, default switch or full cold rerun. Actual counterbalanced
serial order AB/BA per family (eight workers, one archive at a time, no changed
CPU affinity). Whole owner wall129.300s, exit0, cleanup2.676ms ECHILD.

## Actual exact readback and timing
All eight fresh own-original and four fresh old/current comparisons pass
identical checks, same-input native semantic tuples and deterministic raw
path/mode/size/SHA. CLI 72 checks,332 raw members58,091,126B per archive;
casts368 checks,1176 raw members183,815,158B per archive. Every member of
each original and fresh lossless raw archive independently rehashed.

Current/old ratio per counterbalanced pair (wall, worker tree CPU, native
receipt elapsed sum, archive self CPU):
* CLI: 0.78997 /0.79518 /0.90390 /1.23450; 1.00901 /1.01666 /1.03757 /1.00916.
* Casts: 0.95812 /0.96561 /0.96763 /0.92559; 1.05030 /1.04282 /0.99881 /0.84688.

No systematic isolated-current slowdown established; two pairs and
different execution order/host conditions do not support causal speed
claims. Native elapsed sums are observed wall receipts, not native CPU.
Worker tree CPU is RUSAGE_CHILDREN delta of reaped worker and its reaped
descendants. Original concurrent archive wall includes queue delay, fresh
archive measured separately and synchronously.

Historical CLI phase elapsed13.540→21.045s (+7.504s). The 59 unchanged
generated-native-ELF process-owner intervals sum6.771→12.327s (+5.556s),
while direct sealed observer native wall sum1.473→1.282s and archive queue
wall0.613→0.693s. Largest owner interval increases: upgrade-M3 +1.314s,
E3 +0.611s, output-overflow +0.586s. Owner interval is start-to-exit-observed,
including actual execution, scheduling and supervision; does not identify
native CPU or launch-only cost. Fresh CLI owner interval sums old/current
8.039/6.943 and6.473/6.568s. Cast historical native receipt elapsed5.241→7.663s,
phase elapsed12.714→18.862s; fresh pairs do not reproduce the original increase.
Remaining arithmetic wall intervals include other host and native work, source
validation and scheduling; no causal attribution claimed. The exact original
and fresh per-owner intervals are in the raw receipt bundle.

## Actual raw bytes
Two lossless split ZIPs, verify exact full/part hashes in bundle-parts.json.
The deterministic-raw-by-sha ZIP contains 781 unique actual exact input/output
members totaling198,714,794B (packed4,644,737B). Includes actual original
requested compiler/ref/source/etc input bytes and all deterministic emitted
and input/output raw members from one actual fresh archive per family. The
same deterministic raw path/mode/size/SHA mappings independently verified
across all12 original/fresh archives. Reconstruct each deterministic raw
member by SHA using exact full archive manifests, no generated replacements.
The raw-receipts-and-manifests ZIP contains85 byte-exact raw requests,
reports, process receipts, full original/fresh archive manifests, fresh
readbacks and owner interval partition (packed1,669,190B). All full raw
archive SHA values preserved. Non-deterministic host logs in the full raw
stage archives are not duplicated in the deterministic raw bundle; full
original/fresh archives remain in observed evidence. Recombination and each
ZIP member independently verified. This evidence is diagnostic only, DENY_ALL.

Reproduce with paired_phase_diagnostic.py --base <directory containing actual
1844-cold.cold and1888-cold.cold source exports and reports> --output <new path>
--pairs 2. Then partition_owner_intervals.py and package_diagnostic.py using
actual completed observed output. A refused or timed-out worker is retained,
not retried. No current full cold, installed/service or production claim.
