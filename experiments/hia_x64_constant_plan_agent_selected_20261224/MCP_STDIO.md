# Dedicated local constant-plan MCP transport (experimental)

This is an additive descendant of the independently reviewed source-only
constant-plan Worker (#1446; commit `47f5de9caf8a85450c838eaedcd590410f073191`).
It does **not** modify or register the ordinary Hepta/HIA 12-tool catalog,
hepta-runtime server, transport, source-pair owner or installed release.

## Selection and use

An operator starts a new local stdio MCP process, with an explicit separate
profile, exact adapter/Worker/catalog/backend digests, a clean reviewed producer
source checkout (#1433), a separately pinned Z3 solver root and a private 0700 local
scratch directory. The adapter is not a general process execution or filesystem
service. It accepts only the three exact constant-plan tool contracts from the
reviewed auxiliary catalog; the client must use structured MCP content.

Example (all paths absolute; separate clean #1433 source rather than the
descendant repository's current checkout):

```sh
python -I -B /path/to/experiment/mcp_stdio_adapter.py \
  --profile hepta.hia.experimental.agent.constant-divide-mcp-stdio.v1 \
  --worker /path/to/experiment/worker.py \
  --catalog /path/to/experiment/catalog.json \
  --source-root /path/to/clean-reviewed-1433 \
  --solver-root /path/to/pinned-z3-4.15.4.0 \
  --scratch-root /path/to/private-owned-0700-scratch \
  --expected-adapter-sha256 c77eb889e38c4cfe82eb5d25a0985cfdf8168a2758c12bf05b0566582c077360 \
  --expected-worker-sha256 5a55af8e91a0ff7736303dd7822b509e1cffae38356f9486ad5c3257aac01dd3 \
  --expected-catalog-sha256 6f405d833a52f97d80b5ac75f58051b71e5d38bd15c9e8e5979596bbafe97a3d \
  --expected-backend-sha256 ea98b2ac2bf2c7219a479a38a4dc8dced07de688a833fc9aa7f2e8abfb25565b
```

Requires isolated nonoptimized Python and jsonschema 4.26.0, inherited trusted
operator process environment, and the original Worker prerequisites. The adapter
first invokes the actual Worker installation manifest; it does not accept a
caller-supplied manifest. All Worker/canonical catalog/profile/backend pins must
match, and the Worker independently checks the reviewed source and solver.
The adapter checks the pinned Worker file/catalog again before each selected
call; the Worker rechecks source and backend after successful work.

MCP 2025-11-25 stdio handshake: initialize, notifications/initialized,
tools/list (one page), tools/call (only exact listed names/arguments), ping.
The server explicitly accepts this protocol version only; no dynamic version
fallback. No network listener, prompt/resource/sampling, deployment, ordinary
owner or arbitrary tool dispatch. JSON-RPC errors or Worker structured
`isError` responses are explicit, never silently replaced with a legacy route.
Responses are constrained to 64 KiB **including newline and JSON-RPC envelope**;
input messages to 1 MiB including newline; overlong/unterminated input closes the
local process after refusal. The child output is read through bounded pipes,
40-second outer deadline, with process-group cleanup on failure. Session IDs
are bounded, unique, JS-safe, at most 256 requests per process. Duplicate JSON,
noninteger/nonfinite values, batch messages, unknown calls and private authority
fields fail closed. This is a narrow, serial local profile, not a general MCP
server or async cancellation/task provider.

The exact Worker result is in MCP `structuredContent`, with the same exact
selected catalog output schema; text is a short pointer and not a duplicate
proof blob. The exact proof JSON bytes, object bytes, original canonical plan
bytes/hashes and decimal strings remain intact. Worker rejects with `isError`
true and a structured rejection. JSON-RPC protocol/transport failures return
JSON-RPC errors. Unknown tool names never reach the Worker.

## Proof and scope

The adapter never interprets or optimizes a machine plan, converts a decimal
field to a floating point number, or replaces the direct producer/checker.
The original Worker performs source identity, original explicit plan binding,
direct ELF object creation and complete original supplied-byte verification.
A verified object is still only inline bytes from a Worker-owned ephemeral
create-only result, never linked/executed/adopted. The target remains
x86_64-linux-gnu, ELF64 only. No stable artifact store, keyed durable replay,
tenant/auth/policy/receipt ledger, ordinary Runtime registration or installed
production authority is asserted. A transport success is not a complete
self-hosted compiler claim.

## Reproducibility

Run `test_mcp.py` with exact producer source, solver, private scratch, new
qualification report and transcript outputs. Run `rmcp_observer.rs` against
that transcript using the unchanged locked Runtime rmcp 3.9.0 codec,
serde_json and base64 dependencies (a distinct small observer binary, no
Runtime crate replacement). The observer decodes positive JSON-RPC envelopes
through the actual typed Rust codec, compares exact tool schemas and structured
results, and does not itself grant a tool registration.

The raw transcript is retained privately; the checked-in qualification and
receipt records contain bounded summaries and exact content hashes. No local
machine paths or credentials are part of the public receipts.
