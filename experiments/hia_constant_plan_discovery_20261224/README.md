# Explicit HIA constant division plan discovery (experimental)

This is a **selected, read-only discovery and compilation experiment**. It is not
an active MCP registration, installed worker, execution lease, ordinary tool
authority, or production profile. Nothing here changes the existing default
catalog, source-pair selection, or ordinary assembler.

## Why exact wire numbers matter

The three proof-gated machine-plan providers accept canonical integer values in
their internal plan JSON. A generic agent or web relay using IEEE binary64 JSON
numbers can silently round values. This is especially serious for division
reciprocal constants, where the proof is intended to establish equivalence for
all 64-bit inputs, not just small examples.

The opt-in `hepta.hia.experimental.explicit-plan-exact-wire.v1` transport
represents **divisor and magic as canonical ASCII decimal strings**. The
receiver rejects duplicate keys, inappropriate numeric values, leading zeros,
Unicode digits, floating-point values, unknown keys and any out-of-range u64.
The small shift remains an integer in [0,63]. After exact checked conversion,
the original proof-gated provider must still validate the bound canonical Core
digest, divisor, function, target and complete candidate object. Wire schema
validation does not imply equivalence; no proof or publication can be skipped.

`wire-manifest.json` contains the transport schema and complete examples using
exact strings (use it for generic JS consumers). `manifest.json` contains the
original Python integer-plan evidence and should only be read by an exact
integer parser; its numeric JSON examples are deliberately retained to expose
the transport issue. The experimental receiver does not accept that format on
the wire.

## Reproduce

Use an explicit reviewed Hepta source checkout that contains the exact six
provider and independent validator files pinned by source SHA-256 and commit in
both manifests. The producer must use its existing independent proof solver.
Python needs the existing Hepta dependencies, `z3-solver`, `jsonschema`, and the
actual Node runtime for the double-precision relay test. The scripts use only
disposable create-only object paths; they do not execute generated objects or
change defaults.

```sh
python3 -B wire_discovery.py /absolute/path/to/reviewed/Hepta
```

This regenerates only the experimental wire manifest in this directory.
The original discovery generator accepts the reviewed source and exact commit
object repository separately. Keep all source identities pinned.

Observed actual results:
- 21/25 original integer JSON plans lost precision through Node parse/stringify.
- 25/25 explicit decimal wire relays preserved exact canonical plan bytes.
- 25 create-only proof-gated objects reproduced the previously verified object
  bytes exactly; no object execution.
- 338 malformed transport refusals and 25 well-shaped wrong source digests
  refused at the real provider without publication.

## Integration gate

A future isolated worker/provider may expose these schemas as a separately
selected discovery profile only after actual cold-start identity, exact source
catalog projection, runtime request/response, proof-gated artifact custody,
ordinary-vs-selected negative controls and deployment evidence. No such
integration or authorization is asserted here.

This experiment is published after integrated source train #1441 at exact
7703495b38f04d1b550bad4750f51b1e892e8693. The six provider/validator
source pins in the manifests were independently matched against the original
three reviewed source commits and these integrated source bytes. The integrated
selected suite passed 189 tests, but other Word64/cold/service gates are not
covered by that selected run.
