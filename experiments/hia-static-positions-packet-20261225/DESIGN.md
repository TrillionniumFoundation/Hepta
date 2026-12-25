# HIAPOS03 proposed separate native position-only static filter
Source-only audit, not yet built or tested. No original owner/parser/default or
registry change. No execution of parser-emitted Core or machine-code programs.

## Original behavior and hard scope
The genuine prior v3 parser is SHA256
74c25f683478f544b9e263f64da2d170d2f9a71284f29434eb8d8147734e97c2
(source); 48dd22e8157b6f747875c0c992956ae947849cbd9b6b9642815a1c25f356b032
(actual image). Original generate_hia_assembly_core_frontend.py parse/append/mark
and hia_assembly_core_native.py establish the protocol; v3 lexical fix changes
neither positions nor mark. Offset 136 is positions selector (1), 144 record
count, 0 privately emitted Core length, 48 phase, 112 line, 208 version, 240
reason. Each mark writes exact ordered 128-byte LE16Q record (missing fields
all ones), at workspace 65536+128*index. mark sets native LIMIT when a record
would overflow workspace; append sets same native LIMIT on output saturation.
Original public positions wrapper allocates 65536+(len(raw)+1)*128 workspace,
8MiB Core output, returns both Core and records on success; throws on failure.
Original position rows are *not* fully decoded source map; host decode_positions
mechanically expands paths, 1-based Unicode columns and original byte spans.
No claim about full native rendered source-map JSON.

Static original unchanged selfhost_exec entry caps input/output/workspace at
1MiB each. Raw source input cap 1,048,576 (no header). Static record capacity
(1,048,576-65,536)/128 = 7,680 rows, raw record bytes max 983,040.
Private original parser Core output is still required and bound to 1MiB.
No output Core included. Envelope output max 983,112. Explicit new 72-byte
header LE <8s8Q>: HIAPOS03, original raw numeric return, native version (3),
reason, phase, line, raw source length, original successful private Core
length (0 on refusal), record count (0 on refusal), followed by exact
128-byte records on successful original parse only. Transport exit0 with
envelope is not parser admission. Existing HIAPRE03 (render-only Core packet),
HIALIN02 and original native positions API remain unchanged.

On private output saturation (emitted>=output capacity), or position
workspace saturation (native limit and count>=min(7680,len(raw)+1)), return
existing static LIMIT/exit3 empty. Conservative equality saturation on refusals
is intentional even if underlying cause might differ: never infer an exact
original larger-domain reason. Success exactly 7680 records allowed if output
not saturated; count must also <=len(raw)+1 as original. For a refusal of any
kind at full record capacity conservatively refuse transport, not a guessed
parser result. For original shorter workspace bound saturation use the same
conservative min bound. Source length, real version, reason/phase/line checks
and original status relations mirror prior HIAPRE03; no synthetic retag.
Underlying private output and workspace may mutate on refusal, as original;
static stdout is empty on transport failure. No claim of raw flat canary
transactionality past preflight. Copy exact successful records from separate
workspace to output after original parser returns, no private Core execution.
The original assembly body suffix must match exactly except private entry
f0 renamed f41, unchanged 40 helper definitions. No added syscalls/host runtime.

## Predeclared proof
- Reuse prior #2111 exact raw fixtures with full original positions allocation
  and 8MiB output; verify exact unchanged v3 status/phase/reason/line on shared
  unsaturated domain. On success compare byte-for-byte ordered original 16Q
  records, exact count and original Core return length; decode both independently
  using ordinary decode_positions for identical normalized source-map nodes.
  Compare original source SHA, original byte spans, strict UTF8/comment/CRLF,
  repeated spelling, Unicode JSON literals, v1/v2 and error cases.
- Add canonical dense const/call/parameter families; use original actual
  positions-mode oracle to locate exact 7,679/7,680/7,681 record counts (do not
  assume per-op cardinality until measured). Include a known dense family
  whose original succeeds with >7,680 records and private Core <1MiB; late
  malformed after record saturation and early lexical/malformed precedence.
  Keep all actual failed prospective controls. Separately audit private Core
  output saturation; if record saturation always precedes it for available
  families, do not claim an isolated position-mode output-cap fixture.
- Original source exact 1MiB and overcap; exact record-cap success where actual
  feasible; prior source, empty, malformed UTF8, mixed global-preflight reasons,
  no program/packet execution; argument, empty PATH, stdin EOF. Flat wrapper
  controls output<72, workspace<65536, and exact output/workspace conditions;
  no claims outside the explicitly tested shared domain.
- Two historical-admitted B3 builds of flat and static each (0/255 fills),
  exact bytes and independent RX/static ELF readback. Only execute this
  purpose-built source-position filter, not emitted Core or program output.
  Keep actual raw request/stdout/status receipts and original owner admission.
