# Public completion v1

This is a separate API capability contract. It does not change the original
public Codex CLI pilot or its HOLD status. No model request has been performed.

## Scope

The new standard-library entrypoint accepts an explicit public configuration
with one exact dated OpenAI model revision and finite input/output/total token
and wall budgets. The caller supplies that revision; this document does not
claim any example model is available. The ceilings are 8192 total tokens and
60 seconds. The byte reservation is not a proved tokenizer bound.

The only messages are fixed public constants requesting {"assembly":"READY"}.
There are no tools, functions, file tasks, private paths, skills or crossfile
coordinator inputs in the payload. Existing openai_chat.py is unchanged and
supplies fixed-origin HTTPS/TLS, complete response bounds and usage helpers.

Default operation prepares an identity-bound plan without reading the API key.
A live request additionally requires --execute, the exact prepared plan SHA256,
and an explicit OPENAI_API_KEY environment value. CLI login is not a substitute.
The adapter does not inspect credential stores. Current key/model availability
remains absent or unknown; this implementation is not permission to call a model.

At most one transport attempt is allowed per invocation, with no retry or fallback.
A plan is not a single-use billing authorization; repeating an explicit invocation
can make another request. A valid full
server usage receipt is preserved before any token/content rejection. Incomplete
or invalid receipts leave cost unknown rather than recording a zero-cost model
run. Reasoning and cached details are retained without double counting. Parsed
response hashes are not original HTTP-wire hashes or independent billing proof.

The injected test seam always labels accepted fixtures OFFLINE_TEST_ONLY and
OFFLINE_TEST_VALIDATED; it cannot claim a live provider response was accepted.
The CLI has no fixture-response option.

Consumers must require exit zero, a complete final COMPLETE record and EOF,
with no later failure. A deadline crossed at final stdout flush emits a later
HOLD record and a nonzero exit. Transport timeouts are not a complete external
process owner; bounded outer supervision remains the caller's responsibility.

## Explicit configuration

The public JSON file has exactly `schema`, `model` and `budget`.
The schema is `hepta.public_completion_config.v1`. Model contains exactly
`provider`, `name` and `revision`; provider is `openai`, and revision must end
in a valid YYYY-MM-DD date. The caller selects and confirms availability of that
exact revision. No model is selected by default.

Budget contains exactly `input_tokens`, `output_tokens`, `total_tokens` and
`wall_seconds`. Token values are positive integers at most 8192; input and output
each must not exceed total. Wall time is finite and greater than 0, at most 60.
Do not put a credential in the public configuration.

Default CLI operation is prepare-only:

```bash
python -I -B tools/provider_adapter/public_completion_v1.py --config /absolute/path/public-completion.json
```

Execution additionally needs `--execute` and `--expect-plan-sha256` with the
exact hash returned by prepare. The programmatic execute entrypoint applies the
same identity check. A changed configuration or either source digest changes the
prepared plan. No credential value is written into the plan.

The output allowance is sent as max_completion_tokens. Input/output/total limits
also govern acceptance of server usage; they do not prove a pre-request hard
monetary cap. Top-level prompt plus completion must equal total; nested details
are retained with type checks, not independently reconstructed billing. Valid
usage is recorded only after model and request identity match.

The response contract conservatively rejects any tool/function-call field,
including an empty one. Compatibility with an actually authorized revision
still needs a real future observation. Deadline checks cannot cancel a blocked
synchronous stdout write; a caller needs separate bounded supervision.

## Offline controls and actual status

```bash
python -I -B tests/test_hia_public_completion_v1.py
```

All 18 offline tests passed on Python3.12.16 in 0.340s. They cover closed dated
configuration and finite budgets; complete UTF-8 and unique-key ordinary config
files; plan mismatch before transport; missing credentials; complete usage and
reasoning/cache details; model/request identity; over-budget and invalid-answer
accounting; pre-dispatch and late-response deadlines; credential withholding;
fixed HTTPS serialization and TLS context; no redirect/retry; incomplete,
oversized and duplicate JSON responses; partial/late publication; and isolated
help/prepare/missing-key CLI from another working directory.

Network construction is blocked except for explicit in-memory HTTP fixtures.
The real serializer and default TLS context are inspected without a TLS
handshake or external HTTP request. CLI subprocesses receive an explicit clean
environment with no API key. Mocked transport results remain offline evidence.

These are contract tests, not live provider qualification. No model request,
token charge, NDU improvement, installation or whole-pipeline qualification is
established. The original CLI pilot remains HOLD. Actual API credentials and an
authorized exact revision remain prerequisites for a future live observation.
