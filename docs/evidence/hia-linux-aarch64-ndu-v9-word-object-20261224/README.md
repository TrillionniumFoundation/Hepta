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
