# Actual native general assembly physical UTF-8 coordinates (explicit experiment)

General physical source-byte location projection complements the finite
structural path map: this is not a grammar parser, binder, ordinary AST/SSA
validator, source admission or authorization. The original
`hepta/hia_agent_assembly.py` physical source and ordinary source-map
reference, and `tools/hia_source_locations.py` diagnostic byte-column
reference, are unchanged and pinned. Original grammar/Core admission is
mandatory. The native state is unauthenticated; the host relays exact raw
bytes in order with their zero-based physical offsets. A refused partial
stream discards all location observations. No host calculation substitutes
for the native coordinates.

The four pure scalar HIA v8 exports initialize, step, query and finish.
The bounded packed state stores the physical LF line, raw-line UTF-8 byte
count, completed Unicode scalar count and strict continuation/CR mode.
Query selectors return one-based physical line, byte column and scalar
column only at completed Unicode boundaries. Physical CR counts as a
character/byte before its paired LF, unlike logical grammar trimming;
ordinary token spans do not include the CR/LF interior. All interior
multibyte selectors are zero; a bare terminal CR or incomplete sequence
refuses. Strict UTF-8 continuation ranges, overlong/surrogate/out-of-range
sequences, BOM and the original C0 control rule are retained. Original
1 MiB source, 16,384 physical lines and 16,384 raw bytes per line bounds
are unchanged, including CR counted in line byte budget. Arbitrary
forged state cannot establish any source authority. The source has
only scalar operations/calls/CFG; ten checked shifts have literal
amounts under 64, independently checked on admitted Core; no imports,
memory/ownership operations, or claim of complete all-input machine
refinement.

Actual direct B3 on exact #1702 parent
`5eeb378bf008d70921eef9cae3702146a9a755a6` tree
`ac8903994ea8e0fb5646b56dea26416c9cecf88b` used original
`admit_cold_build` on fresh exact PASS report SHA
`90b14348693b194cbdb7b4720207742adfd82ccd77058c61b01353795d24cec5`
and actual B3 SHA b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96.
Two actual direct native object builds are byte-identical and the
short-output control refuses transactionally. GNU ld links actual object
only, no imports, relocations or initializer. Exact 13,456 bytes of
object/linked/live sealed RX pre/post; unrelated sealed inode refuses.

Actual independent owned observer under unchanged 20+3 phase budget:
- 2,433,968 native calls, 24,546 complete coordinate rows and 3,016 ordinary
  admitted source-map boundary matches, including original diagnostic
  column and byte-span calculations.
- 307 retained streams (217 accepted,90 refused), including ordinary
  v1/v2 source maps, Unicode whitespace/comments, CRLF/final-line forms,
  control and malformed UTF-8, random deterministic Unicode and bit flips.
- 11,264 full representative transition streams: all 256 next bytes
  from each of the 11 mode prefixes, four continuation suffix lengths.
  595 accepted/10,669 refused exactly against original strict source
  reference. Compact raw row identity retained in the report.
- Actual exact physical line, line-count and 1 MiB source boundaries and
  overflow refusal; complete raw step replay, sampled coordinate checks
  for large bound streams rather than an allocated full map.

Reproduce `author.py --source-root <exact1702-root> --check`, then
`qualify.py build --source-root <exact1702-root> --compiler <B3>
--cold-report <exact original pass> --output <new directory>`.
An explicit previous compiler development mode is separately labelled,
never a current admission. The actual run used exact current #1702
admission only. The outer experiment itself is not a fresh cold
qualification of this added source tree. No default source map routing,
installed/service/production selection or full HIA closure claim.
