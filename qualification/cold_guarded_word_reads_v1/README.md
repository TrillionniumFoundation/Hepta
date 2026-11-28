# Guarded pure reads in the cold native backends

The cold endian and bulk backends read each complete word through an eight-iteration byte loop. Their `word` and `get` helpers now use the existing `buffer.load.u64.le` operation after checking the complete eight-byte view. The original byte loop remains the exact fallback. No writer, control-entry check, emitter, admission bound, scalar cache, workspace layout or bootstrap root changes.

`tools/hia_seed_word_reads.py` accepts only the two retained parent sources and verifies the complete inverse AST. Both current HIA backends still compile through the original V1 native root. `constant_program()` retains the exact intermediate source for the earlier constant-address and scalar-cache checks.

## Actual native component results

`tools.qualify_hia_seed_word_reads` rebuilt the original and current backends from their sources through the original four roots. The retained run passed all of the following checks:

- 49 original control-entry programs produced identical complete machine images.
- Five current construction inputs were freshly assembled and projected by the original native roots. Their entire emitted images and diagnostics were identical.
- 35 actual truncated-input invocations retained their original return code, stdout and stderr.
- 2,378 original/current memory controls covered both read helpers, short source/output/workspace views, zero and extreme indexes, disjoint views, exact aliases, partial overlaps and random layouts. Each compared the complete 512-byte allocation, return or SIGILL outcome, and an independent expected allocation. All 2,587,264 bytes of raw memory records are retained.
- Fifty alternating executions of the five real input wires used 2.680312 child CPU seconds in the original backends and 1.312420 seconds in the current backends. This measures those backend invocations; it is not a whole-chain speedup claim.
- All 53 preseed invocations and native source-contract generation passed. Of 36 retained preseed products and current roots, 32 were byte-identical. Only the two changed backends and their two flat images differed. The current driver and all six final preseed products remained byte-identical.
- All 30 selected source checks passed without skips. The three old whole-policy hash failures in the guarded controller-read fixture were independently reproduced by loading the parent commit's Python modules from Git objects. The corrected test compares the entire current policy before and after its read transform, retaining the complete original byte loop, exact guard and checked-in HIA equality. The original assertion, failures and parent-source hashes are retained.

Source preparation retained all 1,293 authority paths, 249,361,095 source bytes, all 60 qualification phases and all 479,882 qualification nodes. It changed only the source contract's exact source hashes. The original outer 240-second, native 180-second and cleanup 3-second limits remain unchanged.

## Reproduce the native component

```sh
python -B -m tools.qualify_hia_seed_word_reads \
  --bootstrap native/bootstrap/linux-x86_64/bin \
  --output /absolute/new/component-directory
```

The workflow runs this actual native suite and retains its full evidence even on failure. The original constant-address suite and complete cold qualification remain separate gates.

## Retained evidence

The complete 877-file archive contains the original and current native binaries, inputs, full outputs, all memory records, the original four-root construction calls, 53 preseed calls, native source-preparation evidence, product comparisons, source tests, parent-fixture failures and the actual tested source changes. The archive holds 83,991,389 uncompressed bytes; each member and the complete archive has a SHA-256 entry in `verification.json`.

The retained archive is `/home/qq/hia-cached-construction-evidence-63dc/guarded-word-reads-v1.tar.xz` on AI395. It is 3,784,644 bytes with SHA-256 `8d21fed7bd2d9972362f72262b698d84409d9e52babac1a8e732b80ce8d1f531`.

```sh
python -B qualification/cold_guarded_word_reads_v1/verify.py \
  --archive /path/to/guarded-word-reads-v1.tar.xz
```

This verifies retained bytes; executing the component command above performs a new native comparison. At the time this component evidence was frozen, complete seven-stage measurement and a new original-budget cold gate were still pending. PR #989's original full cold failure remains retained. This evidence grants neither whole-cold qualification nor permission to remove unreplaced implementation stacks.
