# Native durable-job-control release and installed selection

This profile adds `hia_job_status_v1` and `hia_job_cancel_v1` to the existing
eleven HIA tools and three audit tools. It has sixteen public tools. The original
fourteen-tool service, original catalog, nineteen-role controller manifest and
all of their qualification scopes remain separately identifiable.

## Native production graph

`tools/generate_hia_job_control_v1_release.py` authors
`examples/hia_bootstrap/release_stage_job_control_v1.hiastd`. The release owner
registers this graph after the complete previous twenty-eight DAGs, as source
catalog stage 35. Every original stage 1–34 record remains byte-identical. Stage
34 builds the wheel tools; the final release envelope is assembled after the
registered DAGs, so this stage's five products are ordinary release members.

The new graph captures exactly 74 sources and compiles its 68 assembly inputs
twice with the ordinary source builder. It changes ten controller leaf sources:
the two service leaves, SDK request leaf, four bridge leaves and three audit
leaves. All other controller composition roles, ABI prefixes, packers, source
kit checks and independent complete-ELF delivery checks are the original ones.
The original stage-11 graph still reproduces its complete retained bytes.

| Release member | Purpose |
| --- | --- |
| `hia-mcp-job-bridge-v1` | Original job-entry ABI with exact operation binding and versioned status/cancel dispatch |
| `hia-mcp-request-audit-v1` | Original audit behavior plus the two exact versioned route names |
| `hia-mcp-service-jobs-v1` | Native service with both new products embedded and their full digests checked |
| `HIA_JOB_CONTROL_V1_CATALOG_EXTENSION.json` | Explicit two-tool extension; the original catalog is retained |
| `hia-mcp-job-control-v1.json` | Native-produced profile binding all new products, three original products and all 74 captured sources |

The descriptor is produced inside the native graph. Its hexadecimal digests
use the existing `source_worker_install_identity` mode-2 protocol. Sources are
recaptured and compared before the owner accepts the stage. The graph retains
the original 8,192-node, 2,048-handle and 1 MiB recipe limits. Authoring the graph
does not qualify its execution.

The explicit native source-authority and cold-source catalogs include the ten
new leaves, extension and recipe. Python authors and readers remain development
tools. The unchanged distribution frontend sources are regenerated through
normal imports after explicitly updating their release-author dependency pin;
this is a source relation, not an inherited cold qualification.

## Selecting an actual installation

The ordinary protocol-03 native Worker installer still produces the real Worker
entry, six worker profiles, original runtime configuration and original
nineteen-role controller. At the end of its existing entry recipe it additionally
publishes the sixteen-tool service as `native-mcp/hia-mcp-service`, and the
original fourteen-tool service as `native-mcp/hia-mcp-service-legacy14`. Both are complete
native ELF files copied from the authenticated release registry, with their whole
digests checked during publication. The Worker image construction preceding
these publications is unchanged. Protocols 01 and 02 retain their complete
original entry recipes.

The installer publishes the profile and catalog extension under `native-mcp/`,
plus `native-mcp-profile.json` at the installation root. Installed publication
names are distinct from the release products retained in the same native owner
registry. The original duplicate-name refusal remains in force, and importing
`hia-mcp-service` still retrieves the original fourteen-tool release bytes.
This native-produced selection descriptor pins
both installed entries and the two data files, declares protocol 03's default
sixteen-tool profile and names the separate fourteen-tool compatibility entry.
The installed default invocation is:

```text
INSTALLATION/native-mcp/hia-mcp-service RUNTIME_CONFIG CONFIG_SHA256 CONTROLLER_MANIFEST MANIFEST_SHA256
```

`tools/hia_mcp_job_control_v1_profile.py` is a read-only development and acceptance
reader for that selection. It requires explicit release, source and installation
paths; exact source commit and tree; the complete profile pin; the selected and
original installed config pins; controller manifest pin; actual native Worker
installation-result pin; package pin; and the installed Worker image pin.

The reader checks complete bytes using owned, non-symlink, single-link regular
files. It checks all 74 source paths against their Git blobs and modes, all new
and original product digests, every controller role and the original catalog.
The service uses the real `hia-agent-worker` and `worker.json`, not a replacement
workload. The Worker image must match the explicit image SHA and the actual
native installation result's `native_worker_executable_sha256`. The
`worker_sha256` configuration field is a source identity and is never used as
an executable-image digest.

The installation result uses the original mode-8 native binder fields, including
the six worker profile paths and digests and the controller manifest identity.
The reader does not manufacture `installed` or `source_attested` wrapper fields
that this producer did not emit. Its result file is independently pinned and
all six referenced profiles are read back completely.

For acceptance, only `state_dir` may differ from the original installed runtime
configuration. Every other value and JSON type must be identical, including
the Worker timeout, artifact roots, host authority and five native-job roles.
The selected private controller namespace prevents a concurrent old-profile
audit reader from interpreting versioned tool records that it does not admit.
This is not a claim that old and new audit namespaces can be mixed or migrated
without a separate contract.

The reader additionally requires that installed default descriptor and all four
referenced installed files, including publication modes, match the independently
pinned complete release. It returns the installed default entry, not just the
optional versioned name in the release depot. The compatibility ELF keeps its
own explicit name and does not alter the original stage-11 service bytes.

The reader emits the exact native argv and input pins. It sets release, Worker
execution, public lifecycle and original fourteen-route qualification flags to
false. A successful selection is only admission to those execution gates.

## Execution gates that must remain distinct

The original fourteen-tool current-native consumer retains its default/false
distribution pair, original cold and installed rebuild budgets, real native
Worker installation and original public tool behavior. The new installed
sixteen-tool consumer must use products from that same frozen source and actual
release, with an explicit new profile identity.

The new installed lifecycle must reuse the original real `hia_artifact` Worker
fixture and Linux input lease. A new 0600 single-link artifact is held with the
write lease until actual public acceptance, exactly one new original job,
request/owner/child identity and a live held pidfd are all proved. The lease's
original five-second deadline applies both to the SIGIO timestamp and the final
return. A private pause executable is only a component fixture and cannot
substitute for this installed Worker gate.

Public durable cancellation addresses the exact operation accepted by that HIA
call. Status and cancellation cannot create another job. A cancellation ACK is
followed by complete original request, started, owner, child, cancel, exit and
witness records, the native terminal proof and the held child pidfd becoming
terminal. The original thirty-second terminal deadline includes the final
inventory and proof checks. Crash/restart uses the same original operation and
request key and checks the complete job inventory.

The original 114 launch cases, 79 cancellation cases and pending-RPC cancellation
case remain full independent gates. `notifications/cancelled` only cancels a
pending MCP request. It does not qualify durable job termination. Original
completion and same-key checks still bind full Worker stdin/stdout and account
for every auxiliary read job.

The component campaign's real public cancellation and restart observations are
retained separately, including earlier failures. They demonstrate the versioned
route implementation with private owned native tasks; they do not qualify an
installed Worker, whole cold build, complete release or the legacy Runtime's
136-route catalog. No catalog bytes are relabeled to claim that larger scope.
