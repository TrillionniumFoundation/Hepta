# Explicit stdio BOM profile source controls

This checkpoint precedes any full service campaign under the new framing profile. The original 1,146-case a041 campaign remains FAILED with four cases; this change does not qualify it.

The five historical qualifier/reader/corpus files remain byte identical. The default framing selection remains historical. The new named framing profile is accepted only with the fixed a041 reference and changes exactly one existing case's label and expected response IDs, adding an exact successful initialization/ping comparison. A complete two-edit inverse restores the historical selected qualifier; all 1,146 input bytes, timeouts, worker count and other comparisons remain unchanged. Matching failures do not pass the new positive check.

The compatibility decision is grounded in implementation commit `00861c39a8605743ecf26ff1420f57a519d64dc4` dated 2026-11-29 and retained c703 request/session authors. RFC 8259 section 8.1 permits parsers to ignore a leading BOM; it does not require accepting it and prohibits generators from adding one. This profile preserves the pre-existing stdio parser choice. HTTP/Core JSON behavior is unchanged.

The original 13 source controls plus four new controls passed (17 tests, no skips; unittest 1.539 s, outer 1.6405207089992473 s). The first isolated unittest launcher could not import `tools`; its failure is retained. The corrected launcher explicitly selects only this frozen source root. Source maps before and after are equal. CLI help accepted the new option. These are source controls, including the existing synthetic startup child fixtures; no actual reference or native service was launched by this checkpoint.

The three changed source files, original outputs and maps are published together. Full protocol qualification requires a separate actual campaign against a frozen complete service and independent complete readback.

Primary references: <https://www.rfc-editor.org/rfc/rfc8259#section-8.1> and <https://modelcontextprotocol.io/specification/2025-11-25/basic/transports#stdio>.
