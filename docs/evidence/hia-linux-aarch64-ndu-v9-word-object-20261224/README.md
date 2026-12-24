# Exact NDU split source, Linux AArch64 object-only gate

Input source from immutable [#1457 tree](https://github.com/TrillionniumFoundation/Hepta/tree/f5a1a01b5960e15b9a50ad797e0135f4d2df1b77), its exact structurally split source and original x86-64 selected module manifest. Both source and manifest content were independently recovered by blob identity and SHA-256. The original Linux AArch64 producer actually refused the unchanged, whole v9 Core with `E_HIA_PROGRAM_PROFILE: Core schema lacks a reviewed direct AArch64 lowering`. Source verified as 201 functions, 2084 blocks, 11323 operations; all prior supported opcodes remained covered except 638 v9 word operations.

The explicit Linux-only v9 extension reproduced the exact original source and two original 1MiB foreign entrypoints. Reverified/publication object SHA-256 `ffdaa55d4fc724f40dc1a3e2e92b4e1f8d5bda463110fcad0ac47d1e470164ba`, 1,073,992 bytes. 24 public wrappers include 22 existing incidental scalar entries, not the x86 module owner's two-wrapper visibility restriction. Actual text 1,033,656 bytes. The independent object decoder traversed all 225 complete function ranges, 1,229 actual CALL26 (862 internal and 367 original closed libc), 5,731 internal B26, 3,105 B.cond, and 638 actual v9 word-window operand slot/guard target/endianness bindings. No source split, cap increase, code optimizer or source-level fallback occurred. Maximum frame 13,984 bytes under existing 64KiB limit.

Strict source gates: 42/42 tests (original AArch64 source controls, v9 Word Memory VM suite and four new tests); historical 9078 object/text comparisons and three original v8 object hashes unchanged. Local supplied-byte guard/endian model 11 UNSAT queries, 5 SAT wrong-formula/endian controls; seven actual instruction/branch/slot mutations independently refused. The original v1-v8 object route, x64 default and Mac/Android scalar profiles are unchanged; existing profile descriptor comparisons preserve the historical baseline after explicitly extracting the four new Linux word opcodes, v9 schema and two pre-existing scalar module profiles.

Reproduce with the exact two sibling-source files:

```sh
python -B tools/qualify_hia_aarch64_ndu_word_object.py \
  --source /path/to/q32_final_response_owner_hcl2_split.hepta \
  --original-x64-manifest /path/to/selected-module-set.json \
  --output /absolute/new/output
```

The retained JSON is object evidence, not linked, loaded or executed machine evidence. It does not establish Linux AArch64 host qualification, physical Mac/Razr execution, Android/Bionic/Apple ABI compatibility, all-input whole-program correctness, formal absolute safety, production authority, or full native HIA selfhosting. The original x86-64 typed module and native HCL2 owner remain separate. Available x64 host probes did not expose qemu-aarch64; no cross-target execution was replaced by an incompatible host. Authority remains DENY_ALL.

## Combined-source development replay

The integrated candidate combines #1482 (`0a1e856287be4ef8e9b4be70d99e268aecbf65e1`) with #1474's Linux v9 word-memory extension and #1458's fail-closed hosted owner guard. A further control emits a real four-word-op v9 object and publishes it only in the clean scope; republishing under selected Core ARM64 composition or private Core intake refuses before admission and leaves the original bytes unchanged.

The distinct [combined report](combined-object-observation.json) records the fresh object-only result on the exact source registry (2207 members, support contract SHA-256 `36cc54cfe92756cc054930c53e7c4a6e114fc360fce0df9c22bbb56c34f2357b`). All 78 targeted tests ran without skips in 9.303 s (test log SHA-256 `fd093d007c6075ec7d7c21fdc17b43bb61f5f3d24b57e3883985e94435c17b13`). The complete NDU object and text are byte-identical to the historical object; the declared implementation digest changes to bind the integrated guard and current source. No new cold qualification, linked/loaded image, physical ARM64 execution, default switch or production authority follows. The predecessor's full cold timed out at the unchanged 180-second qualification budget with 11/38 admitted phases and cleanup complete; that result is not inherited as a pass.
