# Separate explicit Word64 borrowed effect-subset producer pair

The original physical matching-cold #1399 Word64 target fixture reached actual native object INVALID 4294967295, before any bridge or target execution. Retained original object packet is 2,500 bytes SHA-256 d2665ce5a0cc59a20b60ff42f62f6937bb01016fd6a6dec8e62546e63bbe617d and wire SHA-256 e420c687b7f0610c07b449c34ae2a25d1c070cf2e848654fadd324a31d33fcfb. The actual scratch error was 65 at the first original read/trap-only function declaration (mask 10), despite the complete workspace accepting declared subsets and requiring a full public mask 14. Original native report SHA dd3a7d8cdb6101b2ebf326cc7fa7a7e4e003762bcd9708472ee08ebde0c03e41. This failure is not a timeout and is not reclassified as success.

The new explicit experimental source pair is derived from exact #1420 source `9a82b6d732ea3458b25f44ca1c5e7a611d092e07`, tree `2db532e7d7aeb2adb1ca565801fc9e9afc00a695`. Both original owner source hashes match the #1399 originals. Independent author replay verifies original complete bodies and changes only frontend f1 (import metadata invalid-mask sentinel) and object f4/f7 (borrowed module frame/import and local declaration effect subset). Required per-operation and callee-declared effects, exact second-pass signature and mask equality, resource origin, duplicate alias checks and full read/write/trap public entry remain unchanged. The original namespaced ELF symbol includes the full parameter/result/effect name. Alloc/unknown bits and duplicate/unknown effect strings remain refused. This does not widen ordinary v1 selection.

The object has 89 functions / 1,111 blocks / 6,072 operations; frontend 49 / 703 / 3,272. Original 128/1,536/8,192 module limits and all original signature capacities unchanged. Existing literal cache, module header, import/export tables and schema flag intervals are explicit in the author receipt and disjoint. No change to their location. Old source files remain untouched.

## Actual finite Direct-only observations

Four complete original/new HIA sources were emitted by the actual Python-host Direct x86-64 machine backend. The explicit private borrowed-byte extent remained 1 MiB; actual fresh owned process used 20 wall / 10 CPU / 3 cleanup seconds, 256 MiB address space, 8 MiB stack, no compiler imports in child. Original caps not enlarged. In an earlier diagnostic preparation attempt the ordinary Direct wrapper correctly refused an oversized 16 MiB extent. The wider linker was **not run**, and no cap was widened. This receipt covers 21 actual calls and a separate ELF symbol comparison, not the G3 owner, linker or target execution.

* Reproduced exact old observed packet on both frontends, old object refuses with unchanged output; new returns a 2,120-byte ELF object (SHA-256 8926752f…).
* Existing mask-14 packet and complete emitted object bytes exactly match old/new. Narrow import old frontend and old object refuse; new frontend packet matches independent oracle and new object returns 1,136 bytes.
* Both object producers retain atomic refusal, output and guards. New object rejects missing read or trap for actual operations, missing required callee effects, narrowed public entry and invalid import effect bit. New frontend rejects unknown/duplicate effects with original metadata status 4294967291. Frontend output storage is original temporary work output, not an atomic publication buffer.
* Actual ELF hidden definition and import match the full name including e0a; a forged e0e import differs. The unchanged original linker source compares full symbol bytes, but this test does not claim actual linker refusal. Complete future paired G3 frontend/object selection, original native graph/whole-Core, native linker, fixed-point, original target behavior, slot bridge, and ordinary admission must remain real separate gates. No ordinary selection, release or production authority.

The actual report is `direct-observation.json` SHA-256 938d110d6468e1b772ddee399615a1cfb3f9ca24636ef298e385b58b905d8316. Original owner exit0 and complete cleanup SHA ee3a12aad5cb3527884dfbfe98ff4627819afc743ffc54144b681d56e3b4bd28. Raw process custody retained privately. The checked-in fixture is unchanged source/packet data from the observed refusal; it contains no host/account paths.

Reproduce on the exact clean original source checkout (not the evidence commit), using explicit new output outside that checkout:
```sh
python -I -B author.py --compiler-root /absolute/frozen-1420 --output /absolute/new-authored
HIA_COMPILER_MODULE_V4_OUTPUT=/absolute/new-transport \
HIA_COMPILER_MODULE_V5_OUTPUT=/absolute/new-transport \
python -I -B qualify.py --compiler-root /absolute/frozen-1420 \
  --authored /absolute/new-authored --output /absolute/new-direct-observation
```
