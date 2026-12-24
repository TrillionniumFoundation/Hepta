# Explicit finite native HIA-asm.v2 authoring convenience grammar

A separate bounded experiment, exact parent #1616
`0af7a975d998181bc655f9894766007a959dafed`, tree
`66bc07ab69ce3603e3169a3a990239963f96ae95`. Existing ordinary v2
syntax is **not new admission**. This experiment recognizes exactly the
existing two-function pure scalar source pattern, using `block entry(*)`,
`factor:u64 = const 17`, and `call helper(a,b)` (the original typed
second call similarly). Function header still uses `entry(entry)`.
Ordinary `entry(*)` in a function header refuses. Separate tag11 native
DFA, preserving #1660 tag8, #1665 decimal lexer, #1670 experimental
hex projection, and immutable ordinary parser/source validation.

Exact original source bodies are unchanged after the existing ordinary
v2→v1 canonical projection. Pure HIA raw-byte DFA checks exact fixed tokens,
required/optional ASCII horizontal spaces or tabs at original gaps,
LF or CRLF, bounded decimal factor 0..2147483647 and exact 1024 physical
byte cap. Host relays only raw input and native scalar state; it does not
supply parsed factor, packed descriptor, layout or machine op records. State
is unauthenticated caller-relayed data, **not** an admission authority.
Prior #1650 native packed parser and #1647 planner/encoder bodies exact
except experimental module/export label. Independent original checker and
source Core validation mandatory. Host ordinary canonicalization is an
independent provenance check, not HIA-native generic source canonicalizer.

Native source Core `40e4001cc824f0b604082ea5435956931ba5d5df5e5d877e12ba3aa5c6946518`.
Actual source table 420 rows / 42 logical tokens / 15 lines.
Seven ordinary-admitted exact text variants per factor17/128 including
canonical, expanded spaces, tabs, CRLF, mixed HWS/LF/CRLF, no indentation
and exact 1024 bytes. Full native raw offset trace, physical count and
ordinary v2→v1 source maps/migration for each, exact five expanded entry
parameter and three short-attribute byte extents, including actual native
factor digit offsets. All raw and v1 source identities preserved;
all canonical Core bytes equal exact original per factor. Four
layout/strategy native machine outputs each: 56 actual objects per run,
exact equality to prior actual independent #1654 original objects and
actual #1650 packed parser comparison oracle, never substituted bytes.
Extra native bounded decimal boundary metadata cases 0/1/127/2147483647
are not target executions.

Two actual deterministic independently repeated runs: 39,730 native
grammar calls; 5,830 fixed/state refusal observations (2,896 fixed
single-bit substitutions per run, 2 replayed actual remainder because
they initially form whitespace), 68 unsupported complete input refusals
(16 ordinary-admitted per run); 28 supported source variants, 112 actual
native source/layout objects. 1025 bytes refuses at offset1024 even
when ordinary accepted. Unsupported includes different v1 skeleton,
explicit v2 entry/const/call forms, bare CR, split tokens, extra blank,
comments, renames, wrong call dataflow, raw hex, and decimal outside
bounded planner profile. These are refusals of the experiment, not all
ordinary grammar refusals. Actual old tag8 #1660 checks old v1 accepted,
v2 refused, old tag11 refused. Initial new DFA correctly refused extra
pre-decimal HWS; corrected only explicit optional HWS at that grammar
position before rerunning complete tests; no old control changed.

Fresh independent original supplied-machine proofs: 840 exact prior
solver queries (728 UNSAT,112 SAT domains), complete original narrow
pure source semantics/relative calls/tail and reviewed stack/ABI model;
229,376 fresh target full RAX/six callee-save/RSP ABI calls, exact loaded
RX bytes before/after. 2,159 persisted independent identity checks and
two byte-identical native source/machine/proof/ABI receipts. Raw controls
losslessly compressed, per-variant source projection/traces retained,
proof SMT bodies deduplicated to canonical eight subjects (all fresh
per-object query identities in qualification). No whole ISA proof,
generic v2 parser, native B3/full compiler, installed, default,
owner/effect/loan/security, production activation or physical device claim.

Run author.py with exact #1650 source_desc.hepta; generate.py with fresh
output and exact #1654/#1650 actual results; qualify.py with same fresh
output and #1654 receipts; repeat with distinct output-repeat. Readback.py
verifies both persisted runs, compress_controls.py losslessly reconstitutes
raw controls; old_profile_control.py checks exact old #1660 actual native
artifact. Original ordinary Hepta #1616 and existing independent proof
solver pinned local environment.
