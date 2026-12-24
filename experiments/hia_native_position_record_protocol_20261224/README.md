# Explicit native HIA position record protocol semantic projection

This is a substantive package semantic-owner experiment replacing the record
validation decisions of the original hepta/hia_assembly_source_positions.py
decode_positions in an explicit experimental bridge. It intentionally does not
switch the ordinary package route, delete the Python package owner, grant any
authority, or claim a whole HIA rewrite. See SEMANTICS.md for exact native
stage and original error precedence mapping.

Native HIA performs original raw coordinate fold and UTF-8 validation,
frame/count checks, kind/path/flags compatibility and context index
validation, span range/boundary/declared-line checks, function/block name
context, ASCII classification, absent/ASCII/JSON value mode, surrounding
quotes, all complete JSON string lexical/escape checks, and expanded origin
classification. The host still transports bytes and exact sixteen u64 record
words, performs exact Python input type interface checks, fixed stage call
sequence, safe array storage/lookup, memoizes already accepted spans within
an immutable raw input, and final Python strings and dictionaries. Python
JSON decoding occurs only after complete native validation, for final string
materialization. No host semantic prevalidation. The scalar relay has no
authenticated authority; inclusion and acceptance of raw source positions is
not ordinary grammar/Core or machine admission. The original accepts bare CR,
BOM, C0 and all valid UTF-8; no tighter grammar/line cap is introduced.

Actual corrected-source observation: 2,340,598 native calls, 8,350 exact
differential calls and 9,463 attempted record rows, 639 accepts and 7,711
exact original ValueError refusals. All 17 exact original protocol fixture
tests pass including the 1 MiB raw source. Closed table path/kind/flag matrix
includes legal/unrecognized/high u64 inputs; individual and multi-fault
record controls compare exact first bad field/error string. JSON escape matrix
includes all ASCII bytes after each relevant prefix, raw Unicode, malformed
escapes, empty strings, escaped lone surrogates, null/absent flags and
expansion origin paths. Source control is exact original module SHA256
2478ec226eab60db26ca5b1d0544b3fa2fa2e06220d3bac3be4c465895339b10,
fixture SHA256
750bf4e3493c7de6fcb8a58a2d2c99a752d2bc216e8fabe01cf3cbb1c63cb484.
Both bytes also match the observed #1822 frozen source copy; historical
exact #1702 parent 5eeb378bf008d70921eef9cae3702146a9a755a6 tree
ac8903994ea8e0fb5646b56dea26416c9cecf88b remains the reference source.

Actual native producer join: original independently admitted historical
#1702 B3 b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
compiled exact original source-position-producing assembly frontend to
1c7f14326a0bd41e473006ed25d7b102e91e2bafdcb5117082e307291226d61b.
69 original V1/V2/loan/refusal/map sources produced 1042 actual original
128-byte records; their full resulting dictionaries are byte/value exact
against original package decoding and original parser location lists.
These records' source and record/output digests are retained in the scoped
report; individual raw record payloads are not separately archived.

New native projection uses the actual stock x64 native machine emitter, not B3:
source SHA256 9a87b0043e4f016fe0dadcfa4674c5f27e319b8808e08a4edf7633fdc7b57068
Core da79704082b28b4bac5902b8e38c0f421dc442a8b2657f0a61d40aba6db50825
object c8a6d02167d5abd31f051a665cfcedb0b910dc91918826f06576b41a2d7d6be3
linked 57d2a80abd4efa793e71ae1dfeb007cbe0521e9dbab5ca7e2543059a78670192.
Two original stock emissions (object and shared) per owner; first and
corrected owner object/linked files exact identical. Complete live 34058 text
bytes before/after, original abort import and exact 57 CALL32 relocations.
First observer run passed all 17 exact fixtures but failed importing optional
jsonschema through an unrelated original test dependency. Its terminal
failure and fixture log are preserved. Exact source fixture literal extraction
fixed only the isolated observer; actual fresh owned rerun passed under
unchanged 20+3 seconds. No dependency install or limit change.

Actual corrected report SHA256
e735f49b5fb4938895a2b64ea5904d586a86370a5f692ebc3d8c40b42f1f6065.
Actual original producer report SHA256
9b4e0f45d398458929a28f126f9602ab93ed009515c7e36298c13a8c1f1a7f5b.
Native reference semantics remain original; no new default, production,
installed, added-tree cold, guest or B3-projection qualification. No previous
guest target preflight refusal retry or workaround. No benchmark claim.

Reproduce with exact original historical #1702 source and cold B3:

    python3.12 -I -S -B author.py --source-root <exact-1702> --check
    python3.12 -I -S -B producer.py --source-root <exact-1702> --compiler <exact-B3> --cold-report <exact-1702-cold> --output <fresh-producer>
    python3.12 -I -S -B qualify.py --source-root <exact-1702> --producer <fresh-producer/original-producer.image.bin> --producer-report-sha256 <actual-producer-report-sha> --output <fresh-qualifier>
