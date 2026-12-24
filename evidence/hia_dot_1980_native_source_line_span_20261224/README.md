# Physical LF source-line span (developer-only native candidate)

This candidate independently implements the display-only `hepta.hia_diagnostics._line_span` operation on a bounded byte frame. It does not select an installed component, bind diagnostics to execution authority, alter admission, or remove the original oracle.

- Request: little-endian 32-byte header `<8s3Q` (`HIALIN01`, one-based line, source byte count, reserved zero), then exact source bytes. Total <= 1 MiB; maximum source = 1 MiB - 32 bytes.
- A valid frame requires positive u64 line id and exact declared length. A malformed frame returns 0xffffffff; insufficient output returns 0xfffffffe. Both preserve entire output/workspace preimages.
- On a valid frame/output capacity >=40, returns exactly 40 and writes five u64 words (present, line, byte_start, byte_end, end_column). Absent (selected row nonexistent or selected row not strict UTF-8) returns all zero words. The kind and constant column 1 are mechanical display literals; no admission signal.
- Only LF separates physical rows, including the final empty row. A CR is removed only if immediately before a real LF; terminal/lone CR otherwise remains. Validate only selected row UTF-8; preceding/following malformed bytes do not affect its location. Valid scalar sequence width counts Unicode codepoints, not bytes, graphemes or rendered columns. Reject overlong, surrogate, malformed continuation, truncated and >U+10FFFF sequences.
- Independent proof uses unchanged Python oracle, exact earlier malformed SDK/CLI examples, admitted frozen #1953 compiler and current authoring code, sealed native observer, two same-image compiles, complete unchanged source/workspace byte checks, output suffix canaries, explicit bounds and malformed controls. No default migration or whole-language equivalence claim.

The frame domain is bytes plus positive u64 line numbers, not the full Python object/type domain. The retained host oracle still owns unsupported inputs and larger sources. Generation and qualification are developer-only. No release-selection registration.

## Actual bounded developer proof

- Source assembly SHA-256 `eb581d4c0c17c69fdea8b0ad952c7921ee95682e9c87a3b98f9e60d2ef160353` (16,013 bytes).
- Frozen #1953 cold PASS report SHA-256 `2dc1f9c63613afbaec21dbb18c008bc94c93a324e754cbf1a4086b9d4533631b`. All 5,365 frozen source identities admitted by original gate; manifest digest `5442e17bcef51ac77ff211d296c123128e72dcb2beeccf99339c337f179e4b02`.
- Compiler SHA-256 `b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96`; native observer `830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30`.
- Two separate native builds (workspace fills 0 and 255) produce identical 20,973-byte candidate SHA-256 `4751d23be93c95230cf3663f0927c2a4fa21ea409da19cdc1c585be7c5acad69`.
- 203 actual fresh native executions; 3,194,321 request bytes, 11,199 output bytes, 12,874 workspace bytes examined, including 12 malformed/capacity refusals. 13 original SDK/four-CLI refusal cases agree exactly; the nine known-line cases additionally executed candidate; four no-line cases retain absent span at the unmodified host boundary.
- Complete raw source/output/workspace comparison, not merely selected output fields. Report SHA-256 `3aab9f0226173922c185c91afc516c83d897b629baffbc3c5869a7ca931300b4`. Elapsed fields are observational, not performance claims.

Reproduce with the exact #1980 authoring/host-oracle checkout, and #1953 frozen cold export and original cold receipt (paths are operator-local):

```sh
PYTHONPATH="$CURRENT" python -B tools/generate_hia_source_line_span.py --output source_line_span.hepta
PYTHONPATH="$CURRENT" python -B tools/qualify_hia_source_line_span.py \
  --compiler "$FROZEN/qualification.evidence/B3.image.bin" \
  --observer "$FROZEN/qualification.evidence/native-observer.elf" \
  --admission-root "$FROZEN/source" --cold-report "$COLD_REPORT" \
  --source source_line_span.hepta --output fresh-proof
```

The generator/proof are held as developer evidence rather than registered runtime tools. No installation, selection, loader, checker or product runtime changes. 
