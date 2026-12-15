# Bridge attempt 001: actual mathematical failure retained

Lean exited 1 after 5.238294519 seconds, with timeout=false. The frozen 60-second limit was not changed. All 12 prepared input/observer files and 781 toolchain files were identical before and after. The complete 15 original files total 230,575 bytes and were each read back from their actual public Git blob.

The first error is input.lean:1238:46: the two-parameter decoder used an invalid multiline record layout after some. Related round-trip, decoding and arity-control errors are consequences of that parse error. Four independent proof-step issues were also reported: two redundant simp-only steps made no progress, and two String equality branches needed explicit substitution or the opposite inequality.

All 89 requested theorem dependency reports were printed. None of the original 58 reports had nonstandard dependencies. Sixteen new theorem reports contain sorryAx through failed elaboration; this is an actual FAIL, not qualification. There are no explicit sorry/admit declarations in the candidate, and no output is relabeled.

The next revision may repair only this record syntax and these proof steps. The original five models, the eight frozen proposition meanings and all 31 theorem statements must stay unchanged. Every later attempt will use a separately frozen source/diff/input and the same 60-second mathematical limit.

The raw Lean streams, exact kernel input, original source copies, process record and finally observations remain here. Toolchain recovery is separately preserved and did not execute Lean or HIA. No native, VM, installer, or product workflow is part of this result.
