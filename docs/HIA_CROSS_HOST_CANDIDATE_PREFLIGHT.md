# Explicit controller/worker candidate preflight

`tools/hia_candidate_cross_host.py` implements candidate and preflight schema
version 4. It is an independently reviewed qualification implementation. Its
source hashes are separate from the selected Runtime binary commit and the
selected worker source commit. Running the new qualification code does not
change either product identity.

The version 1, 2 and 3 entry points in `hia_candidate_preflight.py` remain
unchanged. They continue to require the measured local Hepta root and interpreter
to match the configured worker paths. A version 3 candidate cannot be relabelled
or have its paths rewritten to qualify a remote installation.

## Required existing inputs

The controller needs an exact, clean Runtime checkout, the separately qualified
native Runtime binary and its SHA256, an explicit private Runtime configuration,
and the independently reviewed complete MCP tool contract. The configuration
must already select an authorized Linux operator host and the six complete
pipeline source fields. Host permissions, worker time and memory policy, and
all non-HIA configuration remain administrator inputs.

The local transport file must be the exact reviewed
`hia_agent_native_transport.py` bytes. The new implementation package contains
the unchanged reviewed `hia_candidate_preflight.py` support file, the new
controller, the fixed read-only worker observer and the pure evidence verifier.
The controller pins these implementation bytes before executing them and
rechecks them after observation. It does not require a local Hepta checkout at
the worker's remote path.

On the worker, the configured source root must contain the exact original Git
commit and complete tree. The original complete-pipeline build manifest, cold
report and producer executable must remain at their selected paths. No cold
build, producer build or native consumer is rerun by this preflight.

## Observation sequence

The controller takes a complete local Runtime source snapshot and pins the
native binary, catalog, configuration and transport. It then performs three
ordered stdio sessions through that same native binary and private configuration:

1. A fixed source observation through the ordinary `process_start` owner.
2. Actual `tools/list`, `hia_describe` and complete `hia_read` discovery.
3. A second explicitly phased source observation through the same owner API.

Each source observation executes only the fixed reviewed Python payload with
`-I -B -`. Its stdin, arguments, configured host, working directory, environment,
120 second process limit and 1 GiB memory limit are bound to the original owner
request digest. The Linux launch must confirm the existing systemd backend.
No alternative command, fallback resource policy, new login or raw SSH route is
admitted.

The payload checks the original commit bytes and tree, reads every tracked
ordinary file, measures its Git blob and SHA256, checks its executable mode and
actual POSIX permissions, and reconstructs the complete Git tree. Git
`assume-unchanged` and `core.filemode=false` cannot hide differing actual bytes or
executable modes. Symlinks, hard links, special files, writable-by-other inputs,
dirty sources and oversized inputs are refused. Git status does not take optional
locks, and fsmonitor/hooks are disabled for these fixed Git observations.

After that complete measurement, the payload reuses the exact original
preflight support's worker inventory and fixed `--installation-manifest`
command. The original command retains its 60 second timeout. The build manifest,
cold report and producer are measured before and after it. A second complete
source traversal must agree with the first. The report retains the full file map
once and both independently measured endpoint identities and map digests.

The controller records the original start request and response, its digest and
job identity, intermediate statuses, every independent stdout/stderr byte
cursor, and authoritative successful terminals before and after the complete
read. Every successful terminal must confirm durable complete logs, original
nonce, zero integer exit status, no timeout/cancellation, synced untruncated
streams and the original terminal publication protocol. A weak earlier
`succeeded` response cannot be hidden by a later strong response. Unknown,
missing, unaudited or failed intermediate observations refuse qualification.

The before and after jobs have different explicit phase bindings. Their source
and installation observations must agree. Controller-local monotonic records
bind them around the complete discovery transcript. No comparison between
different machines' clocks is used.

## Bounds and incomplete work

The fixed source-owner process has a 120 second and 1 GiB request budget. Its
installation-manifest child retains 60 seconds. Controller observation has a
separate fixed 180 second deadline, at most 32 status/wait records and at most
192 reads of 16 KiB per stream. A source report is bounded to 3 MiB, each selected
manifest/cold document to 1 MiB, individual source/producer files to 16 MiB, and
the complete source to 16,384 files and 512 MiB. These bounds do not change the
producer's original 180 second / 3 lane qualification or worker execution
policy.

Every call intent is fsynced to a create-only private evidence directory before
dispatch. The first call is the only `process_start`. Lost replies, unknown
launches, failed page reads and nonterminal observations retain their original
request, key, digest, known job and last cursor. They do not cause a second
start, cancellation or replacement key. An incomplete run writes
`rejected.json` and original partial records. It does not publish a candidate or
passing preflight. Further reconciliation must observe the retained original
identity; it cannot turn a replacement attempt into that original result.

Complete HIA resource discovery retains the existing 64 resource, 512 page,
65,536 bytes/page and 8 MiB total limits. Every issued resource and profile must
be completely read through the actual HIA API and match its original digest.
Raw recovery of underlying files cannot replace these API results.

## Outputs and interpretation

A complete run writes `candidate.json`, `preflight.json`, the four original
discovery captures, both original source-owner evidence files and separately
pinned qualification implementation identities. The private configuration and
all per-call intent/response records remain in the same private bundle.

The v4 candidate explicitly separates `controller`, `worker`, product
`source_pair` and `qualification_implementation`. Its source qualification says
that these actual source bytes, selected producer originals and observed
installation identities agree. Binary build provenance remains a separate
native build review. An interpreter/OS attestation, protection against a
concurrent privileged writer, whole-language execution proof, production
activation and historical state compatibility are not supplied by this probe.

The Mac upgrade policy additionally requires an actual Darwin/arm64 controller,
the selected native binary, complete original tools/resources, both original
source-owner chains and the independent native gate review. An observed Linux
controller cannot qualify a Mac installation. Existing installation approvals,
service ownership, maintenance admission and rollback checks still apply.

Offline unit fixtures are rejection controls. They are never installation
receipts and are not evidence that a worker, Mac binary or producer has passed
the actual protocol.
