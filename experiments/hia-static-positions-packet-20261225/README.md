# Experiment: HIAPOS03 standalone source-position record filter

Distinct historical admitted B3 experiment. This is not a product/default
selection, original full positions API replacement, current cold gate, machine
admission, or standalone whole CLI. The unchanged original v3 parser body
(private f0 rename only) writes Core privately and ordered LE16Q position rows.
The new packet delivers only its exact position records, never executes
produced Core/program output, never adds syscalls.

Actual PASS: 258 input cases, 254 exact envelopes (8 successful positions,
246 original refusals), four conservative empty transport refusals. All 253
prior #2111 raw inputs were reused. Exact 7679 and 7680 record successful
boundaries compared whole records and ordinary decoded source-map nodes.
7681 with privately generated Core only 218053 bytes refuses transport, as
does later malformed grammar after full records and both original large
families. Original 120-function family succeeds at 977540 private Core bytes
but 88130 records; 200-function family has 1633540 bytes and 147330 records.
The latter tests both capacity gaps; no isolated private Core overflow claim.
Twelve control cases include output/record/workspace exact boundaries,
overcap, arguments, refusal canaries. Two fresh native build fills 0/255
each reproduce exact flat/static ELF. Static entry is original 1MiB bounded
stdin/stdout, header 72 bytes and max 7680 records (983040 byte payload).
Transport exit0 means envelope delivered, not admission; exit3 empty means
bounded transport refusal. Original position API has 8MiB Core output and
65536+(len(source)+1)*128 workspace; unchanged, broader than static profile.

NATIVE-HIAPOS03-ARTIFACTS.zip holds exact verified artifacts and source.
Join raw ZIP parts strictly in manifest order and recheck SHA256; it contains
all original terminal receipts, inputs, outputs, actual builds, dense search
and report. REPORT.json.gz is exact original report compressed
deterministically. Scope and exact artifact identities in SUMMARY.json.

Publication raw archive is FRESH-RAW-REDACTED.zip; exact original local raw
archive is retained under its original SHA256 in SUMMARY, with path-only
replacements in request/compile receipt JSON. PATH-REDACTION.json.gz records
all 528 changed member original and published digests. Original actual request
digest references are retained (not a claim that redacted requests retain the
original signature). Every other archive member, including actual input,
output, owner receipts, report and images, is byte-identical to the local
original. No rerun or reconstructed historical raw.
