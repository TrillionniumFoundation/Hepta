# Explicit local x64 constant-division Agent tool worker (separate profile)

This is an **auxiliary, source-only, explicitly selected** Local Worker, built
against immutable Hepta #1433 `bd90516e488799e376243f6eb6dbe71e68438f67`
(tree `cb98231900b55e029547f388f99922d989b5e46b`). It exposes the independent
x64 v1 and v2 constant division plan APIs as three discoverable tools for an
Agent, without changing the ordinary twelve-tool Agent catalog (`679,909`
bytes, SHA-256 `f8db4c9da2e5a2ee4d647df29bb145048e983423b2c846fa1cd25ecf2213e171`)
or any deployed Worker/Runtime selection. It is not an MCP transport, installed
service, production authority, native execution, or a replacement for the
ordinary Rust controller's owner, authentication, journal or artifact store.

## Explicit selection, source binding and exact transport

The administrator must select the exact auxiliary profile
`hepta.hia.experimental.agent.x86_64-constant-divide-object.v1`, an immutable
clean reviewed source checkout, an explicit solver package directory, and a
private existing owned scratch directory. Source commit/tree, direct plan and
checker file SHA-256, physical loaded Hepta module origins and Git blob content,
original producer/checker dependency identities, and Z3/CPython identity are
checked. No ambient `HEPTA_HIA_`/`HIA_` selection is accepted. Actual requests
must also pin the observed Worker, independent catalog and backend hashes.
The original full-input proof remains the publication gate: merely possessing
a matching catalog or plan cannot issue a verified object. As in the original
checker, source snapshots identify source files rather than a proof of loaded
Python/native memory correspondence.

The independent catalog `hepta.hia.experimental.agent.constant-divide-tool-catalog.v1`
contains exactly three tools with closed input and per-tool output contracts:

- `hia_constant_plan_describe`: returns exact source/profile/target/solver and
  catalog identity, including the precise input and result schemas.
- `hia_constant_plan_emit`: accepts one explicit source-bound plan and ASCII
  HIA v8 Core leaf source. Only the x64 Linux SysV scalar u64 division contract
  is admitted. The original v1/v2 producer calls the actual independent
  supplied-byte checker before any create-only publication. The Worker creates
  an object only inside its private ephemeral directory; after verified bytes
  are returned inline, that directory is removed. The output includes exact
  source digest, canonical Core digest, exact plan digest, exact object digest,
  proof digest and base64 exact original plan/proof/object bytes. No linker,
  execution, adoption, slot or persistent artifact-owner authority.
- `hia_constant_plan_verify`: accepts explicitly selected v1/v2 and immutable
  supplied ELF64 object bytes (canonical standard base64), and exact source;
  calls only the independent supplied-byte checker, never the producer. A
  refuted mathematical result returns a rejected envelope with its actual proof
 /counterexample and no artifact bytes. Malformed or unsupported objects refuse.

Exact-u64 plan transport uses
`hepta.hia.experimental.explicit-plan-exact-wire.v1`. The fields `divisor` and
`magic` are **canonical ASCII decimal strings**, never JSON numbers. The
receiver checks exact syntax, u64 bounds, and converts to the original canonical
plan payload before using the source-bound producer. Shift is an unmasked
integer 0–63; v1 and each explicit v2 variant have distinct exact fields.
The readable proof result also uses exact decimal strings for wide operands;
complete raw original proof and plan JSON bytes are transported as base64 with
SHA-256, so a JavaScript relay cannot silently round their integers. No hidden
optimizer, fallback or absent-plan reconstruction is used.

## Actual selected Local evidence

`manifest.json` is the exact observed administrator discovery response;
`catalog.json` is the exact canonical catalog (34,981 bytes, SHA-256
`6f405d833a52f97d80b5ac75f58051b71e5d38bd15c9e8e5979596bbafe97a3d`).
Worker SHA-256 `5a55af8e91a0ff7736303dd7822b509e1cffae38356f9486ad5c3257aac01dd3`,
backend SHA-256 `ea98b2ac2bf2c7219a479a38a4dc8dced07de688a833fc9aa7f2e8abfb25565b`
include actual pinned Core/producer/checker/solver identities.

`qualification.json` records one selected describe, **15 selected emits and
15 independent verifies**, all 30 requests through real Node
`JSON.parse`/`JSON.stringify` relay. All 15 source/plan/object identities match
the prior independently verified synthetic objects across both x64 versions;
complete original proof obligations pass. 84 actual rejected malformed,
selection, source or proof requests (including ordinary tool names and explicit
authority attempts) plus one structurally valid actual independent wrong-source
checker refusal with counterexample `2`. Nine startup profile, pin, root and
ambient-selection controls refused. All worker-owned scratch is empty after
completion. The first test observer had expected a known tool name for a
fractional JSON input; the Worker correctly refused it during strict JSON parse
before tool identity was available. The observer was corrected without changing
the Worker or catalog and every test was replayed. The initial failure hash is
retained alongside the final successful terminal report.

## Reproduction and future ordinary MCP integration

Run this script from the experiment directory, using a **separate exact clean
#1433 checkout** as `--source-root`; this additive draft is not the selected
original Core source checkout. Use the pinned Z3 4.15.4 package directory and an
empty administrator-owned mode-0700 scratch directory. Isolated nonoptimized
Python is required:

```sh
python3 -I -B worker.py \
  --profile hepta.hia.experimental.agent.x86_64-constant-divide-object.v1 \
  --source-root /exact/clean/core-bd90516 \
  --solver-root /exact/pinned/z3-package-root \
  --scratch-root /private/owned/new-scratch --installation-manifest
```

Supply the resulting `--expected-worker-sha256`, `--expected-catalog-sha256`
and `--expected-backend-sha256`, replace `--installation-manifest` with
`--request-json-stdin`, and pipe one bounded ASCII JSON request:

```json
{"schema":"hepta.hia.experimental.agent.constant-divide-tool-request.v1","tool":"hia_constant_plan_describe","arguments":{}}
```

`test_worker.py` uses `fixtures.json` (the prior reviewed synthetic x64 examples)
and the exact source, solver and private scratch arguments, adds a wrong clean
source-root fixture for the selection refusal, and validates actual closed
output contracts. It needs original `jsonschema` only in the separate test
observer and Node for the real relay. No actual artifact is executed.

The distinct ordinary Runtime integration remains a future gate: source-bound
adapter, real MCP catalog negotiation, owner/caller authentication, bounded
responses, durable request and artifact custody and same-key replay, independent
installed/runtime qualification. The Local profile intentionally has no durable
state or request-key contract, and must not be advertised as already having
ordinary MCP replay, installed service or deployment authority. A Local describe
response is 55,509 bytes (no newline); prior measured locked rmcp text-envelope
arithmetic gives 60,946 bytes before owner annotation, not an actual installed
MCP wire qualification. ARM64 and other variants require separately reviewed
selector and result schema extensions. The ordinary f8db catalog and existing
Worker have not been edited.
