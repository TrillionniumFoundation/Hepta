# Cross-host preflight candidate

The existing preflight requires the worker source, producer manifests and
interpreter at their original paths. Its `probe` also starts a local controller
binary. This prevents one unchanged invocation from measuring the actual Mac
controller together with its existing Linux producer installation.

The candidate adds `tools/hia_cross_host_preflight.py`. It leaves the original
preflight source byte-for-byte unchanged. The `capture` role checks an explicit
local Hepta mirror and Runtime checkout against the candidate commits and Git
blobs, then uses the original transport and original bounded resource reader to
collect actual discovery. It does not open remote producer paths or claim remote
source qualification. It records the actual executable identity and invocation,
and observes a normal exit and stdout EOF within the original first 10-second
close budget. Original terminate/kill cleanup cannot produce a successful
capture.

The `join` role runs at the original producer/source roots. It invokes the
original `load_candidate` before and after the original `main verify`, preserves
that verifier's output and `operator_supplied_captures` scope, and uses the exact
Runtime checkout's original transcript and resource verification functions.
Every issued resource page must match an original response and its complete
digest. The join binds the source pair, whole configuration, independently
reviewed whole-server contract, observed binary, observer source, both source
roles and all four captures. It has a new schema and does not masquerade as an
old single-host probe.

`HIA_CROSS_HOST_PREFLIGHT_REPORT_CONTRACT.json` specifies the successful closed reports and the separate
evidence required before an upgrade consumer may accept an explicit new mode.
The existing Runtime upgrade policy has not been changed and does not accept
the new schema. A join is not an installation approval, native-build review,
or proof of either outer durable owner's own terminal record. Those original
owners, their complete requests/logs/exits, the actual native full gates and
live-state/recovery requirements remain separate inputs to review.

The new test entry point reuses the original committed protocol fixtures. It
starts real local MCP processes and exercises real Git identity checks. Its
24 cases passed on the actual Mac against the exact Runtime 39a230 checkout,
including positive complete-pipeline and original-v1 joins, role separation,
identity and policy drift refusals, complete original resource/transcript
matching, retained pending-owner identity, nonzero exit, the original 10-second
normal-close timeout and unexpected trailing output. The wrapper verified all
10,492 Runtime blobs and modes before and after. These are protocol controls;
they are not production backend or installation qualification.

The test command is:

```sh
python3 -I -B tests/hia_cross_host_preflight_integration.py \
  --runtime-checkout /absolute/exact/runtime-checkout \
  --runtime-revision 39a230c0a6db3e6beb67bfb8ac4a153d3ba7a1d5 \
  --report /new/private/controls-report.json
```

The command requires the original `tests/hia_candidate_preflight_integration.py`
and original `tools/hia_candidate_preflight.py` and
`tools/hia_agent_native_transport.py` alongside the new files. No network, SSH,
installed service or device operation is used by these protocol controls.

## Actual two-role operation

Keep the candidate product checkouts frozen at the commits recorded in the
original candidate. The new observer may be copied to a separate private task
directory with its reviewed SHA256; adding it to an older frozen checkout would
make that checkout dirty. Preserve the same observer bytes on both hosts.

On the source host, use the unchanged `hia_candidate_preflight.py prepare` CLI
with the actual producer source, interpreter, original build/cold manifests and
Runtime checkout. Its configuration must already name the actual controller's
SSH target and worker namespace. It may have a controller state path on the
other host: this role does not start that controller. Transfer the resulting
candidate/config bytes and independently reviewed whole-server contract without
rewriting either host's source roots or profile paths.

On the controller host, run the reviewed observer with an exact local Hepta
mirror at the candidate's Hepta commit, an exact local Runtime checkout at its
Runtime commit, and the independently built native executable:

```sh
python3 -I -B /private/task/hia_cross_host_preflight.py capture \
  --hepta-checkout /absolute/local/hepta-mirror \
  --runtime-checkout /absolute/local/runtime-checkout \
  --candidate /private/task/candidate.json \
  --candidate-sha256 CANDIDATE_SHA256 \
  --config /private/task/runtime-config.json \
  --full-contract /private/task/reviewed-whole-contract.json \
  --full-contract-sha256 WHOLE_CONTRACT_SHA256 \
  --runtime-binary /absolute/native/hepta-runtime \
  --runtime-binary-sha256 NATIVE_BINARY_SHA256 \
  --timeout-seconds 60 \
  --output-directory /private/task/new-controller-capture
```

This always reads every resource issued by the original manifest. An incomplete
operation retains its original arguments and owner in the failure receipt; a
replacement request must not be manufactured. Capture never grants remote
source or installation qualification. Preserve the outer process's original
request, stdin, controller record, complete terminal and complete logs.

Transfer the complete capture directory byte-for-byte to the source host, then
run `join` against the original source roots and original candidate/config:

```sh
python3 -I -B /private/task/hia_cross_host_preflight.py join \
  --hepta-checkout /absolute/original/hepta-source \
  --runtime-checkout /absolute/original/runtime-source \
  --candidate /private/task/candidate.json \
  --candidate-sha256 CANDIDATE_SHA256 \
  --config /private/task/runtime-config.json \
  --full-contract /private/task/reviewed-whole-contract.json \
  --full-contract-sha256 WHOLE_CONTRACT_SHA256 \
  --runtime-binary-sha256 NATIVE_BINARY_SHA256 \
  --capture-directory /private/task/retained-controller-capture \
  --capture-sha256 CAPTURE_JSON_SHA256 \
  --output-directory /private/task/new-source-join
```

The original verifier writes a distinct sibling directory ending in
`-original-verify`. The join also retains the original verifier's report and
stdout bytes as JSON companions. Preserve this outer owner's actual terminal
and logs separately after it exits. A successful join does not replace original
native full gates, ordinary retained-owner recovery, live-state compatibility,
maintenance admission, client registry refresh or installation approval.
