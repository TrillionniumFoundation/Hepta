# Explicit mapped HIALIN01 source-line companion: scoped evidence, not production integration

Actual experiment used the exact #1990 source checkout and previously bound local mapped owners; isolated test-only replacement of the line-span display fallback, with no product file modification, no new selector or registry, and no generic parser parity claim.

- #1993 exact HIALIN01 native image and source pins retained. 203 original wire/control requests replay exactly, including original complete request/output/workspace SHA-256 and return values. All 191 valid-frame adapter calls compare exactly to the independently computed host line-span oracle.
- 412 observed live native calls with actual RX mapping and exact code bytes: 203 direct + 191 valid adapter + 18 selected known-line CLI fallback calls.
- Two exact existing mapped readonly profiles, 13 original malformed fixtures, three readonly actions each: 78/78 projected full return/stdout/stderr documents and 78/78 fallback records match the independently rerun **unmodified mapped baseline**. Unchanged mapped baseline invokes its ordinary line-span helper 78 times. Explicit projection invokes it zero times; 60 calls have no known line and remain absent, 18 are actual native line-span display calls.
- Only 6/78 match the ordinary hosted CLI reference exactly (EOF case); 72/78 already differed in the unchanged mapped parser. Do not conflate this exact mapped baseline preservation with ordinary parser parity. All failures remain refusals; no selected build action enabled.
- Explicit source/line domain: total native frame <=1MiB; source <=1MiB-32; positive u64 line. Both one-byte-over and full-1MiB source, plus above-u64 line, explicitly refuse without native or host fallback. Existing structural span precedence, no-known-line type boundary, out-of-scope refusal, and selected-build refusal pass. Exact scope restoration and unchanged helper rosters verified.
- No installed/package proof, no new default, no admission, no production selection or whole-language closure. Manifest mutation/fault controls beyond this scoped matrix remain unqualified.

## Upstream reason gaps, preserved rather than hidden

Read original actual fields in UPSTREAM-REASON-GAPS.json (all 13 source fixtures), and both full 78-row matrices in reports.zip.

| Ordinary exact reason | Native mapped parser existing reason | Observed line |
|---|---|---|
| unsupported control character / byte-order mark | native assembly syntax refused | none / none |
| source is not valid UTF-8 | native assembly syntax refused | none / none |
| line exceeds byte budget | native assembly syntax/representation budget exceeded | 2 / none |
| carriage return must be part of CRLF | native assembly syntax refused | 2 / none |
| expected typed instruction or explicit terminator | native assembly syntax refused | 7 or 8 / same |
| unterminated function; explicit end required | exact existing EOF reason | 5 / 5 |

Specific source lineage:

- hepta/hia_agent_assembly.py::_source first strictly decodes the entire UTF-8 source, then globally rejects C0/BOM, then line count, then per-row byte limit and CRLF. _parse_assembly_document identifies the specific generic grammar fallback.
- tools/generate_hia_assembly_core_frontend.py::parse calls text_valid **before** storing row number at workspace offset 112; returns the generic status when text validation fails. The shared tools/generate_hia_assembly_v2_frontend.py::text_valid fuses width, row, C0, CR, UTF-8 and BOM checks, so it lacks original reason priority and line payload. That shared admission routine must not be modified merely to improve display.
- tools/generate_hia_assembly_eof_diagnostic_v2.py introduces only distinct EOF reason at workspace offset 240 (version at 208); hepta/hia_assembly_eof_diagnostic_v2.py::_render decodes only 0/1 and emits generic messages for all other native syntax/budget failures. The grammar operation fallback also lacks its original reason identity.
- Next tractable display-only work: independently reproduce text preflight reason priority and select native physical line only for the already-refused exact raw bytes. Unknown grammar reason must remain unknown until separately proven parser observation; never invent a line or change acceptance.

## Reproduction custody

The adapter module is the exact tested source. Scripts are operator-path-parameterized versions of the actual experiment; original and normalized SHA-256 values in NORMALIZATION.json. Provide HIA_LINE_SPAN_ARTIFACT_PATHS pointing to a JSON mapping of cli/core/parser/renderer/sha256/preflight/decode/canonical/positions/identity/diagnostic manifest paths and cold report path, matching the exact hardcoded pins in the scripts. Keep #1993 proof/source fixture directory layout as expected by the scripts. Run with exact #1990 source in PYTHONPATH and retained CPython 3.14.4 runtime. The original raw local reports were compared exactly before replacing only the repeated local fixture filename prefix with fixture:// for publication; all diagnostic fields, statuses, differences and relative fixture identities retained. No timing inference.
