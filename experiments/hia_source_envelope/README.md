# Native source-envelope comparison

The source builder can publish a v2 record with an embedded, reviewed HIA
command for the six current source input layouts. The opt-in producers send
assembly to that command. HIA emits the member lengths and complete
HIAREL01 source bundle. Python still forwards bytes, checks each field and
source, admits manifests and cold evidence, and handles publication.
The original v1 selection continues to use its hosted envelope writers.

## Observations

The tested product tree was `aec6b193b7d0771cdd999ca126a6ede30b0100dd`
before adding the experiment files. The parent product tree was
`39e8a3193cb8304c5e737bab6939ea13c3948d98`. All 11 cold checks passed
in 88.75 seconds under the original 180 second limit. A second clean
checkout ran the entire script in a separate output tree. Cold replay
took 73.95 seconds there. The two runs had different cold and builder
receipts but identical product bytes, wire hashes, child counts, negative
cases, test IDs and per-operation encoder counts. See `replay.json`.

The replay denied the hosted batch writers, compile and pack entry
points. It independently observed sealed child executable identities,
operations, stdin and stdout hashes. Bootstrap used 20 HIA invocations,
including the two original source-kit checks. The four product builds
used 43 HIA invocations, including 24 for source envelopes. They consumed
eight batches in six distinct formats. The CLI and machine-encoding
runtime manifests, all ten role images and both release ELF files were
byte-identical to the v1 builds. The largest envelope was 593,771 bytes.
The additional command has a 1 MiB input and output limit per invocation.
The general builder still has its original 64 MiB aggregate bound.

`report.json` contains these observations and the 24 publication refusals.
These cover mismatched or mixed receipts, omitted bootstrap stages, seal
and timeout errors, changed length records, altered bundle fields, changed
payloads and a manifest changed during execution. `tests.json` binds the
six test groups and observations to the comparison. All 192 distinct tests
passed. The checked encoder groups recorded 93,605 native entries and zero
retained encoding entries. The source-builder regression group uses the
original v1 route. The audit independently replays the new v2 bootstrap,
and the selected product tests use v2 where a source builder is requested.

The separate `bounds.py` check executes the sealed ELF directly. The length
record and complete single-member wire each filled exactly 1 MiB. All ten
malformed and oversized cases returned the expected exit status and zero
bytes on stdout and stderr. See `bounds.json`.

## Reproduction

From a clean Linux x86-64 source root, run
`bash experiments/hia_source_envelope/run.sh`. Set `SEED` to the absolute
path of the reviewed executable HIA compiler and `CHECK_PYTHON` to the
absolute interpreter with the offline wheel build dependencies and Z3.
Leave other HIA selectors unset. The measured run used CPython 3.14.4 for
the CLI suite, CPython 3.12.16 and Z3 4.15.4 for checked encoding. Install
the usual project prerequisites, including strace and GNU binutils, and
use a private executable filesystem supporting O_TMPFILE. Each run
retains its own raw evidence and fresh logs under the printed path.
Receipts contain run-specific identities and timings. Compare product
hashes, counts and outcomes across runs. For the standalone capacity
checks, substitute that printed output path for `$work` in
`python3 -I -B experiments/hia_source_envelope/bounds.py "$work"`.

After two independent runs, `python3 -I -B experiments/hia_source_envelope/compare.py "$first" "$second"`
checks those output directories and emits the replay summary.

The script derives pins from its own private fixtures. A deployment still
requires independently trusted pins. No service or release is activated.
Host orchestration, admission, verification, transport and publication
remain in use. This experiment covers the four selected builds only.
