# HIA author-tool checks

The reference revision is `f33d8da316de8fdf27b504371f1a5310997ff548` on Linux x86-64. The [tool guide](../../docs/HIA_AUTHOR_TOOLS.md) includes a runnable C caller.

## Source locations

The [frozen cases](../../tests/fixtures/hia_source_locations/cases.json) have SHA-256 `edd0b6907d0f84aa2645a314a0ae25631569cb236df9de97349fe0a1789d1bfc`. The first blinded run matched all 24 uniquely attributable errors. Among the other 12 inputs, three had a correct primary span and nine returned unknown. No incorrect unique location was reported. Each original rejection, corrected program and stale hash was checked. The compact rendering preserves every primary and related range.

The [repair experiment](repair/) records the separate measurements with actual repair agents. Location accuracy and the ability to solve a task are measured independently.

## C ABI and compiler compatibility

The [full corpus](compatibility.json) records the per-input hashes and export settings. All 178 Core and object identities matched their reference, including 72 default scalar objects and 106 compiled with explicitly declared borrowed exports. The original 153 assembly diagnostics were preserved. All 178 generated headers were also checked independently by GCC 14.2 and Clang 18.1.3 in C11 mode.

The native caller tests use seven HIA exports and compile four calling cases with two compilers. GCC 13.3.0 and Clang 18.1.3 on a Linux x86-64 host both completed the scalar, read-only, mutable and mixed cases. The caller used `-std=c11 -Werror -Wall -Wextra -pedantic -O2` and checked the parameter types, return values, ABI status and bytes surrounding borrowed ranges. The same loaded ELF retained SHA-256 `6aa421a9767058ad0a6fbfa3d5a02b2e348152aa003246cf83969f86595ebef7` before and after all calls. Its generated header had SHA-256 `247f77cf3e77f5d9e7c122d208c7e8e9aa46fc7a83c3222ba1edbd208e7b7809`.

Reproduce the corpus checks from the repository root. Both commands take a
separate clean checkout at the exact reference commit and tree above. The
candidate command imports its checker, emitter and author tools from the
current checkout; only the frozen input bytes come from the reference checkout.
All 178 original source/Core/object/diagnostic/header identities remain required.
The complete reference input inventory and raw bytes are checked before and
after replay. Changes to current HIA examples therefore do not rewrite the old
expectations or silently remove historical inputs. This historical-corpus gate
does not claim coverage of subsequently added current inputs; those retain their
separate source and native qualification gates.

```sh
python -B experiments/hia_author_tools/replay_compatibility.py --corpus-source /path/to/reference-checkout --cc gcc --cc clang
python -B experiments/hia_author_tools/replay_compatibility.py --base-only --source /path/to/reference-checkout
```
