# Actual native HIA AArch64 Linux finite execution

The original GitHub Actions run **47636312293**, job **146040192745**, completed successfully on **2026-12-06**. Its complete original workload passed: **34 scenarios, 354 positive calls, 25 traps, and two negative controls**. This evidence branch preserves the original artifact and a separate reader that checks its raw records without executing or rebuilding target code.

## Exact source and runner

| Item | Actual identity |
|---|---|
| Workflow commit | `665e9989cfc567bf47c4c2abb143801481ab00dc` |
| Executed source commit | `f1defcc186dbc44e87307be0b6e5a3b75ca95f68` |
| Executed source tree | `4a79f9d6f0c80756d219b975eab9ee8634cedd8c` |
| Complete source inventory | 8,976 files; 591,800,546 bytes |
| Canonical before/after inventory SHA256 | `c3b2819470c6cf1f022eeeda3b0a41a772d4c4f4b7dedc00dbbb3b9b83a5fba6` |
| Runner | GitHub Actions 1000084111; `ubuntu-24.04-arm`; actual Linux/aarch64 ELF interpreter |
| Original artifact | 15987293474, `hia-native-finite-consume` |
| Original native report | 200,573 bytes; SHA256 `34dba8f54a418962d74dc73c08dd1faf9c55256c7f3bbf529daecf8b40f75916` |

The workflow started at 12:24:13 UTC and completed at 12:24:48 UTC. The finite consumer reported 6.533883127 seconds. That consumer time is one component of the workflow and is not a measurement of the entire source/producer/build/install process.

This is actual AArch64 Linux execution on a GitHub-hosted ARM runner. It does not attest a named physical board. It does not qualify an installed Hepta distribution, MCP, LAN/disconnection recovery, the separate AArch64-host compiler profile, or general backend refinement. Android physical-device results remain a separate evidence set.

## What ran

The target received the same 34 native-HIA Core objects from the exact prepared archive. The consumer compiled the original finite C callers and linked those callers with the retained Core objects. It did not run a Core emitter or regenerate Core objects on the target. All 34 Core objects in the native output are byte-identical to their prepared inputs.

The original per-command budgets remained 35 seconds for caller compilation, 45 seconds for linking, and 25 seconds for execution. All 106 commands retain their original INTENT, RESULT, stdout, stderr, elapsed time, and terminal-custody records. The workflow retained its original 20-minute job limit.

All 354 successful cases match the original expected values and resource counters. The 25 intended traps returned Linux `-SIGTRAP` (`-5`) for `BRK #0`; the original abort-based reference status `134` remains separately recorded. The wrong-sum negative produced exactly case 0 value 113 and exit 11. The unreleased-runtime negative produced its complete expected values, counters `[4,0,4,1]`, and exit 38.

## Independent retained-byte check

`verify_original_artifact.py` independently checks the official ZIP/tar identities, actual Actions API terminal and runner identity, all 414 prepared files, all 412 manifest payloads, the complete source before/after inventory, all 4,028 source-input projections, all 106 raw commands, all 34 Core/caller/static ELF symbol relationships, all original outputs, and all denominators. `independent-readback-v2/REPORT.json` records the actual successful readback; the two CSV files expose every scenario and all 354 positive calls.

The complete archive contains the official original ZIP. To reproduce the readback after unpacking it, materialize its one retained tar member, then run the reader:

```sh
python - <<'PY'
import hashlib, pathlib, zipfile
root = pathlib.Path('.')
raw = (root / 'original-actions-artifact.zip').read_bytes()
assert len(raw) == 2573998
assert hashlib.sha256(raw).hexdigest() == '05815f582cae0454abd88af2580051010f7231ddd68bc598f8e1fb89c83d2afb'
with zipfile.ZipFile(root / 'original-actions-artifact.zip') as source:
    assert source.namelist() == ['hia-native-finite-consume.tar.gz']
    data = source.read(source.namelist()[0])
assert len(data) == 2650237
assert hashlib.sha256(data).hexdigest() == '08f15f0cabe858539a1e9ccb290da2aa7b5a7b3580a55b019e050e3e36253dc1'
with (root / 'original-hia-native-finite-consume.tar.gz').open('xb') as target:
    target.write(data)
PY
python -I -B verify_original_artifact.py --inputs . --output independent-readback-new
```

This only reads the original records. It does not execute the retained ELFs. Whole-source equality here means byte hashes and modes across the two phases; inode identities were checked around each original read, not asserted equal across phases.

## Preserved failures during evidence handling

The first local unpack hit ENOSPC; its original per-member record is retained. A later local executor reconnection reset `/tmp`, so the same official artifact was downloaded again and matched by full ZIP/tar SHA256. The first remote recovery used an expired signed download URL and ended with HTTP 403/exit 1; its raw terminal and logs remain. A fresh URL for the same official artifact succeeded in a new data-only namespace. No target execution was replayed.

The first independent reader incorrectly required GCC's emitted bare program name `as` to equal the original runner's resolved absolute path. Its source and failure remain in `independent-readback-v1/`. The corrected reader binds both the original emitted name and the original resolved tool path/size/SHA; the original target command and bytes remain unchanged.

The original Actions run is available at https://github.com/TrillionniumFoundation/Hepta/actions/runs/47636312293 . The evidence archive contains the complete original artifact, actual API results, original workflow/consumer bytes, raw workflow log, both independent-reader versions/results, and evidence-handling failure records.
