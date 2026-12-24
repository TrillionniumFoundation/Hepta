# Contextual ABI evidence selector v2: exact additive physical pressure contracts

Versioned independent **evidence lookup**, not ordinary HIA typed ABI admission, executable ABI authorization, installed tool or production invocation. Exact prior selector #1817 v1 commit `5c9e2e23040739022c221b8419d2fc03a1b7b335` tree `0027176e8e161a53eea5e060683bd96d180feaa2`, original 110-row manifest SHA256 `231eb1cfa303e4c2ba6065932bf3eb2c13088a29f943763f0e946cf7b509e800`. Exact prior separately observed stack pressure #1823 commit `d213f7ca801962845e6735ceba188f6f6524490a` tree `5bf0c448844fb6fc345f72623abc212a5f200cf6`, raw terminal report SHA256 `9293e7e1fee3712b84033a27f01a9df3da6fc2221c2c0edbbcfbda5e25f95190`, exact independent pressure-controls JSON pinned. Exact unchanged stock #1549 and unified #1766 retained as in v1.

The prior *canonical row bytes* (all fields, row IDs, full keys, contract digests) are preserved exactly, not recomputed with a new schema. The v1 source, manifest, original proof, query and receipt files are not edited. Six actual previously observed target-specific pressure contracts appended in deterministic order 111–116: two target rows per fp32 ninth stack, fp64 ninth stack, mixed ninth integer stack. Each pressure contract binds explicit physical prototype, argument shape array, physical arity9 or11, logical semantic arity3, exact three selected physical argument indices in logical order, independent changed-filler evidence, prior source and raw object/Core/projection, exact original target receipt/object/packet/report and caps. New pressure raw source/Core/object explicitly match previous v1 scalar FMA or mixed_0 row on the corresponding target. Same numerical source or raw object does not authorize alternate physical shape.

V2 manifest canonical raw SHA256 `2c8cd95a8407ed0f9e6c7fe48210bc13c9e70f79f4367883633ef0bd91bebe3a`, deterministic compact `manifest.json.gz`. Immutable v1 v2 inputs validated by exact digest; original GitHub v1 manifest/selector and #1823 report/pressure-controls reread via exact pinned commits and compared to local original bytes. No prior A64 execution repeated.

## Explicit disjoint key namespace

The v1 key encoding is completely unchanged: target/family/op/arity/three argument physical shapes/result; v1 upper reserved bits remain required zero. V2 adds a separate namespace with bit63 set **only** for exact six pressure keys (and full corresponding 256-bit contracts):

- bits[1:0] target: original target labels x64_sysv_native or a64_aapcs_qemu_guest;
- bits[3:2] explicit stack pressure prototype (1,2,3);
- bits[7:4] physical arity (9,9,11);
- bits[9:8] logical arity (3);
- bits[14:10] original result shape enum;
- bits[18:15], [22:19], [26:23] exact selected physical indices in logical order;
- bits[62:27] required zero;
- bit63 extension marker1.

| Prototype | Physical shape | Logical selected indices | Result |
|---|---|---|---|
| 1 fp32_ninth_stack | 9×float | [0,7,8] | f32 |
| 2 fp64_ninth_stack | 9×double | [0,7,8] | f64 |
| 3 mixed_ninth_integer_stack | 9×uint64 then float,double | [9,10,8] | f32 |

The ignored physical pressure slots remain **not semantic operands**. Original exact three logical input words and the old rejected expanded logical parameter budgets (`raw_parameter_budget`) remain unchanged. No arbitrary stack selection, stack offset input, vector/HFA misuse, installed or ordinary expanded source admission. Pressure keys/digests cannot alias previous v1 keys; any alterable marker, prototype, arity or selected-index bit must match exact full v2 key and contract or refuse.

The unchanged pure machine interface `select_exact(key:u64,d0:u64,d1:u64,d2:u64,d3:u64)->u64` compares full 64-bit key and four consecutive SHA256 16-hex-digit numeric words. A selected nonzero row is still **prior evidence only**. Unknown/mismatched values return zero, including every legacy refusal except six deliberately newly listed evidence contracts (not production admission). The independent textual query requires explicit logical arity and selected physical indices **for pressure only**, no silent fallback, and rejects them for legacy rows.

```sh
python -B query_v2.py --target x64_sysv_native --family stack_pressure --operation fma --args f32,f32,f32,f32,f32,f32,f32,f32,f32 --result f32 --logical-arity 3 --selected 0,7,8
# describe-only route_id zero; repeat with exactly --contract <candidate.contract_sha256> for prior evidence selection
```

Legacy exact same textual tuple and digest still return its original ID; pressure metadata on legacy query refused. V2 high marker is not an authorization capability, ordinary admission and installed fields remain false for every row.

## Qualification

Actual original stock canonical Core both selectors decoded for exact four pure ops and same no-effect five-u64 signature. Original v1 canonical op prefix unchanged byte-for-byte; appended pressure terms only. Independent proof checks all 116 exact row constraints and all unmatched inputs, all legacy-key inputs v1 equals v2, all inputs outside exactly six new contracts v1 equals v2, and each new exact contract v1 returns zero/v2 returns its appended ID. These are all-input Core semantic obligations (not blanket machine compiler refinement). Build both actual direct x64 objects with unchanged stock, require original v1 object identity, compare both actual native results over complete v1 previous corpus and complete extended key/digest/bit mutation corpus. Actual original stock VM verifies v2. New A64 selector direct object only, not executed. Independent read-only textual lookup checks all rows, wrong physical shape/digest/mapping/arity and manifest tamper, without authorizing invocation.

Reproduce with exact v1 evidence directory (all six pinned files), exact #1823 terminal report and independent control JSON, exact stock #1549 and pinned Z3 4.15.4:

```sh
PYTHONDONTWRITEBYTECODE=1 python -B qualify_v2.py --hepta /path/to/stock --v1-dir /path/to/exact-1817 --pressure-report /path/to/1823/PUBLIC_REPORT.json.gz --pressure-controls /path/to/1823/PRESSURE_CONTROLS.json --z3-package /path/to/z3-4.15.4 --output /fresh/private/output
```

No ordinary parser/checker/VM/backend/default, registry/production owner or installation files changed.
### Actual terminal results

- V1 all 110 original rows byte-identical, original canonical pure op prefix1,761 unchanged; v2 canonical Core1,857 ops (96 additive pressure terms). 116 exact-row counterexample obligations plus all other inputs return zero **UNSAT**; eight additional all-input v1 equivalence and exact-six-extension obligations **UNSAT**.
- **50,865 actual input tuples evaluated on each of the independently produced v1 and v2 native machine selectors**, including complete 13,456 key×contract matrix, 37,120 every single-bit mutation, 232 full-digest extremes, 6 extension marker clear controls, 48 same-source cross-family and 3 reserved/unknown keys. The entire exact prior 47,571 legacy input corpus repeated and identical results on both. All six new exact contracts return zero on v1 and appended ID on v2; all other prior inputs/refusals unchanged.
- 235 actual v2 stock VM queries; 1,076 independent textual query controls including all exact rows, wrong physical shape, wrong/missing logical arity or selected indexes, legacy pressure metadata, wrong/malformed contract and describe-only. Mutated v2 manifest with recomputed altered row hash refused immutable manifest digest.
- Original v1 stock-generated x64 object49,144 bytes exact original SHA `b0f0ee479ec67dde2e187a7cb0db6a35589e4b126a1925e1dafe71615f868a5f`; v2 actual native object51,768 bytes SHA `841d6227063905aa3e1b5cd13a7968fd6c56e5deba09419cb82391aab55356de`. V2 A64 direct object64,720 bytes SHA `fa04e4daffe4e4c83438a2905209ae1dc4ab95d795862ab70dedf0f80cf9b0eb` static only, not executed.
- Actual terminal raw report SHA256 `05e83c47b5c6686236ddeb51ea5c940b49eb260fb259a35465aeec379d2214c2`, compact `actual/PUBLIC_REPORT.json.gz`.

V2 adds exactly six detached historical evidence contracts. It retains all old route IDs, key/contract bytes and old negative semantics; no prior physical target rerun, no new ordinary admission, no production activation or executable permission.
