# Installed native Worker journal evidence

An installed Worker result is checked against the native Store and the exact
request that produced it. The selected native Store owns the namespace and WAL;
its admitted query and transaction interfaces define how records are read.
The installed worker, its captured profile, the controller, and the release
inventory identify the implementation under examination.

## Request identity

Keep the public request key, the canonical request digest, the JSON-RPC ID,
and the MCP audit request ID as separate identities. Recompute a durable
request's namespace and key using the selected native request owner and the
actual canonical arguments. Record the tool, context, request key, and digest
from that same request.

A matching timestamp, a similarly named request, or a genuine row from another
request does not establish this relationship. An independent reader must join
the captured input and public response to the exact durable record using the
identities the implementation actually records.

Determine which effects the selected operation defines before expecting a
journal row. Read operations, mutating requests, cost observations, and local
slot leases have distinct effects. A read operation's lack of a mutating
request reservation does not establish a storage failure.

## Capture at the actual observation boundary

Retain the worker's actual input bytes, return status, stdout, stderr, and
public response before teardown. Capture the Store state required by its
native reader at the same completed observation boundary. Preserve the
namespace identity, the relevant WAL extent, and the metadata needed to
interpret those bytes consistently.

The observation must use the captured bytes it hashes. Reopening a pathname
and assuming it still identifies the captured state is insufficient. Verify
descriptor identity and complete extents, use a private immutable capture for
independent analysis, and retain the actual failure evidence if an assertion
does not complete.

Progress records describe only observations that really finished. A complete
campaign index requires every planned command, observation, and original
assertion to finish. A snapshot or a correctly encoded index alone does not
qualify an installed Worker.

## Independent readback

The reader checks the exact namespace, request key, tool, canonical digest,
stored state, and stored response. Where the operation defines artifact,
cost, or lease effects, it checks those records through the corresponding
native Store interface as well. It compares the result with the captured
public response and the producer's observation.

Replay checks use the same complete arguments and identity as the original
request. Refusal checks retain their original invalid input and expected
failure. Missing records, wrong namespaces, substituted captures, incomplete
inventories, changed bytes, and different genuine rows must remain failures
even when surrounding metadata is internally consistent.

A lost acknowledgement or an unfinished native operation cannot be converted
into a completed durable result by an observer. Preserve the actual state and
the worker's terminal evidence so recovery can distinguish publication,
unknown completion, and refusal.

## MCP and process evidence

MCP request auditing records transport lifetime separately from domain Store
effects. The native audit record, shared slot and generation, actual worker
PID and start time, and the kernel lease owner must refer to the same request
when those observations are used to qualify a live call.

Bind the real tool item and its complete result to the selected installed
service and controller. Keep fallback attempts, transport failures, and
partial observations visible. A component test, a process exit code, or an
agent's natural-language response does not replace this evidence.

## Release acceptance

Installed qualification uses the final published package and its verified
source inventory. It retains complete command receipts and independent
readback for the effects exercised by each workload. Source construction,
cold qualification, package reproduction, installation, public-client
behavior, and live activation remain distinct results.

See [CURRENT.md](CURRENT.md) for the accepted release, its actual installed
campaigns, and the evidence that binds those results to the final source and
publication identities.
