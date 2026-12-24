# Contextual physical ABI evidence selector (detached; no invocation)

This source-only discovery/selection artifact joins exact earlier **observed** finite physical ABI experiments, without treating any of them as ordinary language type admission or installed runtime ABI. Exact stock Hepta #1549 `50fa70272c8f5528172b644b21d3d5630890e451` / `7525e5bbc2edd81efe5c127950244954aa06df04`; exact detached unified numeric grammar/oracle #1766 `4b48bd7d8acd0ddcb2e026eb3329d68aec4d61e5` / `bd64486025046f45dd93b4eeec435110437177e1`.

Seven immutable prior experiment families (exact commit, tree, path, original report raw/gzip SHA and Git blob all in manifest):

| Family | Detached prior PR | Case signatures | Target contracts |
|---|---:|---:|---:|
| scalar | #1779 | 12 | 24 |
| vector | #1787 | 12 | 24 |
| mixed_scalar | #1795 | 9 | 18 |
| nonhfa_return | #1797 | 6 | 12 |
| hfa_return | #1800 | 2 | 4 |
| hfa_input | #1805 | 12 | 24 |
| nonhfa_input | #1809 | 2 | 4 |
| Total | | 55 | 110 |

Target labels are deliberately **x64_sysv_native** and **a64_aapcs_qemu_guest**. All seven exact terminal gzip receipts were reread using immutable prior GitHub commit paths and compared by exact blob and bytes against the checked local originals. No old target execution was repeated. New HIA selector executes on native x64 and unchanged stock VM; AArch64 selector object emission is separate unexecuted static evidence only.

`manifest.json.gz` is deterministic compressed exact canonical JSON, uncompressed SHA256 `231eb1cfa303e4c2ba6065932bf3eb2c13088a29f943763f0e946cf7b509e800`. Each of 110 rows binds all the following: explicit target and family, operation/fixture, ordered physical argument shapes and return shape, exact original unified source SHA, generated raw source/Core SHA and original inverse projection hash, raw argument word count and raw output exports, exact original raw/adapter objects and packets, linked text/executable, fixture hash/row count, exact original target receipt and complete target evidence hash, actual prior typed/probe calls, prior report immutable pins. The exact content SHA is a **row contract hash**, not trusted code authority or an invocation token. Ordinary admission=false; installed=false; physical A64=false.

## Machine interface

The pure HIA `selector.hepta` function:

```
select_exact(key:u64, d0:u64, d1:u64, d2:u64, d3:u64) -> u64
```

returns a one-based row identifier 1–110 only for that exact key **and all 256 bits of the content contract**, otherwise zero. The full 64-bit key is target[1:0], family[4:2], operation[10:5], arity[12:11], argshape0[17:13], argshape1[22:18], argshape2[27:23], resultshape[32:28], reserved[63:33] (zero). Missing unused argument slots zero. Four digest words are the consecutive 16 lowercase hex-digit chunks in SHA256 display order, each interpreted as a big-endian numeric word. No memory, effect, privilege, external calls, unspecified signature, installed lookup or native packet invocation. Unknown target/family/op/shape/arity, wrong full digest or any altered reserved bit refuses. Explicit ordinary admission, installed runtime, general executable ABI, physical A64 or other unqualified scope must remain refused, irrespective of source or machine-byte overlap.

The independent `query.py` matches exact textual tuple without using encoded key or HIA machine selector. Omit `--contract` for description only (route_id=0); a successful description contains the exact candidate row and content digest. Supply the exact contract for finite prior evidence selection; this still **does not admit, install, authorize or execute** an ABI:

```sh
python -B query.py --target x64_sysv_native --family vector --operation add --args vector2f32,vector2f32 --result vector2f32
python -B query.py --target a64_aapcs_qemu_guest --family hfa_input --operation add --args struct_f32_f32,struct_f32_f32 --result struct_f32_f32
# Repeat exact tuple with --contract <candidate.contract_sha256> only for exact prior evidence selection.
```

Vector and HFA by-value struct may share the same numeric source, raw machine kernel or even target packet bytes. Their physical shape/family keys and full contract digests remain distinct. The identical raw implementation must **never imply** ordinary ABI interchangeability. HFA return versus non-HFA and mixed scalar versus aggregate input similarly are explicit separate families. No arbitrary/wider vector/aggregate/register overflow/stack/variadic/by-memory carrier or other target is represented.

## Qualification method

`manifest.py` rebuilds the manifest from all seven pinned immutable report files, validates actual target terminal scope and original refusal controls, and generates the exact HIA source. `qualify.py` first compares rebuilt bytes and regenerates the exact source; the **actual stock canonical Core** is independently decoded to symbolic semantics for only const/compare.eq/bool.and/select, no other op. For each exact contract the all-input counterexample obligation is UNSAT; all inputs matching none are independently checked to return zero. Key uniqueness checked exactly. Then the unchanged stock direct native object and actual x64 native selector and stock VM are compared to independent exact corpus lookup. A64 selector standard direct object emission only; no old A64 experiment reexecution. Full proof concerns this pure closed selector's decoded source semantics, not general compiler refinement or production safety.

Reproduce with exact original source, pinned Z3 4.15.4, and local map of seven immutable report files keyed by family names above:

```sh
PYTHONDONTWRITEBYTECODE=1 python -B qualify.py --hepta /path/to/exact-stock --report-map /path/to/seven-local-reports.json --z3-package /path/to/z3-4.15.4 --output /fresh/private/output
```

No ordinary grammar, type verifier, default backend, owner/install, registry or service file changed. Report/tool manifest describes historical finite observations, not a production capability list.

### Actual terminal result

- 110 unique exact prior target rows. Checked all seven immutable prior GitHub report blobs/bytes; exact local rebuild matched pinned manifest bytes.
- Actual canonical Core 1,761 pure ops (661 const,550 compare.eq,440 bool.and,110 select), 110 exact-row all-input counterexample obligations **UNSAT** plus all unmatched inputs returning zero **UNSAT** over five u64 parameters.
- **47,571 actual x64 direct native selector queries**: complete 110×110 key/full-digest matrix 12,100 (110 positive,11,990 refused), all 35,200 one-bit variants of each selected 320-bit key/digest tuple,220 extreme full hashes,48 explicit cross-family same-source controls,3 reserved/unknown keys. Also 223 actual original stock VM queries and 888 independent textual read-only query controls.
- All 24 vector versus HFA-input same-source/raw-Core pairs remain distinct. Six of these pairs even have identical adapter packet bytes; every cross-profile key/digest combination still returns zero. A tampered manifest with a recomputed altered row hash refused the original immutable manifest hash. No ordinary/installed success result generated.
- Stock actual x64 selector direct ELF object49,144 bytes SHA256 `b0f0ee479ec67dde2e187a7cb0db6a35589e4b126a1925e1dafe71615f868a5f`; A64 **unexecuted** direct object61,192 bytes SHA256 `58292fcd95c26707802f9d45f954d323688eb4e5a10804185b3ffdea1a7eac24`.
- Actual terminal raw evidence SHA256 `f2e9edaf28a8d7a4378ef8ee1d45e5d560ad45b366132b0f645082350f1be7d8`, compact `actual/PUBLIC_REPORT.json.gz`.

This closes the finite exact contextual evidence discovery/selection boundary, not ordinary typed admission, arbitrary physical ABI, compiler-wide machine refinement, production install, or further hardware qualification.
