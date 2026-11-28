# Native system Jobctl

## Product and privilege boundary

The release product `hia-system-jobctl` is a static Linux x86-64 ELF. HIA
programs own request parsing, privileged control, process supervision, output
capture, terminal publication and scratch-directory policy. The retained
assembly adapter transports arguments and environment, executes the syscalls
selected by those programs and dispatches their next actions.

The administrator-owned system entry is
`/usr/local/libexec/hepta-runtime-jobctl`. Its root entry consumes the JSON
request protocol for `start`, `pty`, `status`, `read` and `cancel`.
The unprivileged `supervise JOB_ID` and `supervise-pty JOB_ID` modes consume
the systemd credential and state directory supplied by the root owner.

The root owner reads `/etc/hepta-runtime/job-policy.json` and maintains its
registry under `/var/lib/hepta-runtime-jobctl`. Submitted executable images
are not interpreted or executed by the root owner. Requests cannot select
privileged helper images or replace the fixed supervisor. Workloads execute
under the policy's systemd DynamicUser boundary. Its fixed command construction
includes the workspace binding, private state directory, capability restrictions,
`NoNewPrivileges`, `ProtectSystem`, `ProtectHome`, `ProtectProc` and
control-group termination. Network and resource settings follow the admitted
request and policy.

The separate `hia-job-entry` product supplies the nonprivileged Operator
submit, observation and cancellation transport at
`/usr/local/libexec/hepta-runtime-job-entry`. Possession of that transport
does not grant the system Jobctl root capability. Installing release files and
activating these administrator-owned paths are separate operations.

## Native composition and build contract

[The native controller recipe](../examples/hia_bootstrap/release_stage_controller.hiastd)
constructs Jobctl as part of release stage 11. It publishes
`hia-mcp-job-bridge`, `hia-mcp-request-audit`, `hia-system-jobctl`,
`hia-mcp-service`, `hia-mcp-http` and `hia-source-contract`.
It captures the retained HIA sources, compiles them independently twice,
compares the resulting images and uses the native packers. Its delivery
checks compare the complete fixed ELF prefix, each role's call relocation
and all ordered component bytes before publication.

The Jobctl packer is
[system_jobctl_packer.hepta](../examples/hia_bootstrap/system_jobctl_packer.hepta).
The runtime adapter is
[hia_system_jobctl_syscalls.S](../tools/hia_system_jobctl_syscalls.S).
The packet begins with `HIAJCT02`, followed by twenty-one little-endian
u64 lengths and the corresponding flat programs. The header is 176 bytes.
Each flat must contain 1 through 1,048,576 bytes. The completed ELF, including
its fixed prefix, must fit 4,194,304 bytes. The packer checks length arithmetic,
complete input consumption, output capacity and every component extent.
Its workspace must hold the twenty-one cumulative component offsets.

The ordered roles are:

| Position | HIA module | Responsibility |
| --- | --- | --- |
| 1 | `system_jobctl_entry` | Root and supervisor entry dispatch |
| 2 | `system_jobctl_control` | Root request and filesystem control |
| 3 | `system_jobctl_json` | JSON arena decoder |
| 4 | `system_jobctl_request` | Typed Request decoding and rendering |
| 5 | `system_jobctl_start` | Root START and PTY lifecycle |
| 6 | `system_jobctl_record` | Typed persistent Record |
| 7 | `system_jobctl_process` | Fixed systemd command process and capture |
| 8 | `sha256_stream` | Streaming SHA-256 |
| 9 | `system_jobctl_observation` | STATUS, READ, CANCEL and binding |
| 10 | `system_jobctl_terminal` | Typed Exit, Witness and capture evidence |
| 11 | `system_jobctl_value` | Complete retained serde Value domain |
| 12 | `system_jobctl_supervisor` | Unprivileged supervision and credentials |
| 13 | `system_jobctl_spec` | Typed systemd credential Spec |
| 14 | `system_jobctl_spawn` | Workload exec and original-child ownership |
| 15 | `system_jobctl_capture` | Streams, deadlines, cancellation and child observation |
| 16 | `system_jobctl_publish` | Durable Exit and Witness publication |
| 17 | `system_jobctl_scratch` | Engine scratch lifecycle and receipts |
| 18 | `system_jobctl_scratch_directory` | Directory custody and bounded deletion |
| 19 | `system_jobctl_scratch_group` | Original process-group observation |
| 20 | `system_jobctl_supervisor_vectors` | Command and path vector compatibility |
| 21 | `system_jobctl_diagnostic_json` | Typed JSON and environment error rendering |

Each module above has a retained `.hepta` file in
`examples/hia_bootstrap/`. Runtime shared state is 128 MiB and each
syscall plan is 128 bytes. Scratch state, path and persistent binding storage
start at 114, 115 and 116 MiB respectively, separately from captured input
and credentials. Scratch error text is temporary; the capture owner saves
it before child cleanup or a retained-receipt request.

Use the [native source-build and installation workflow in the README](../README.md#build-and-qualify-from-source).
The ordinary release entry constructs this stage from the captured source
and matching cold result. Product digests come from that actual release.
Installing a package does not itself replace a running system manager or
establish the identity of an already active endpoint.

## Request, file and diagnostic semantics

Typed Request, Policy, Record, Spec, Exit, Witness and capture processing
preserves the retained object and sequence forms, field defaults, duplicate
rules, integer types and rejection of `-0` for signed integer fields.
The JSON file reader retains its 1 MiB metadata gate and additional growth
byte. Retained Values include unknown floating values and last-wins object
keys. The specialized Value owner supplies 524,289 nodes for this file
domain.

The diagnostic facet uses the complete original JSON input, 8 MiB of
output and 44 MiB of scratch through its fixed six-word span call. Modes
0 through 9 cover Request, Policy, Record, Spec, Exit, TerminalWitness,
OutputCapture, StreamCapture, Value and TerminalProtocol. Mode 10 renders
the environment-variable OsString error. The caller selects the retained
from-slice or from-reader position semantics.

The facet preserves the first typed error and complete file position.
Its result has no Jobctl prefix or trailing newline; the owner adds its
context afterwards. Unknown fields use the retained IgnoredAny behavior,
including its permissive ignored scalar domain. Typed visitor order is
preserved without introducing a whole-Value preflight.

Failed systemd-command stderr is decoded incrementally as UTF-8 with lossy
replacement, without trimming or adding a total-size limit. The durable
launch-failure record is completed before its diagnostic is published.
File, process and publication failures retain their retry and cleanup
ordering.

## Child ownership, capture and cancellation

Each output stream retains up to 16 MiB. Reads are bounded per turn,
with the 20 ms poll interval and 200 ms post-exit drain deadline.
Cancellation and deadline handling signal only an owned, unconfirmed
original child. Nonblocking observation reports EINTR according to the
retained `Process::try_wait` semantics; blocking wait retries EINTR.

The original child is reaped at its ownership boundary. Scratch
`WNOWAIT` observations do not reap it. A signal, elapsed deadline or
cleanup attempt does not by itself establish confirmed termination.
Capture and terminal records retain the observed child and cleanup facts.

Registry records remain ownership evidence; they are not free-slot
markers. Job identity and request binding are checked before reuse or
a new launch. Internal START observations and best-effort PTY cancellation
retain their respective ownership boundaries.

## Durable publication and lock lifetime

Terminal publication follows file write, file fsync, rename and parent
directory fsync. The Witness hashes the complete actual Exit bytes,
including the newline. Publication failure preserves the observable
partial files and the owned cleanup state. The terminal timestamp is
captured before scratch cleanup and is not replaced with a later
publication time.

Before writing public JSON or root diagnostics to a potentially blocked
pipe, the owner releases its registry flock. Entry phases 2080 through
2082 take the descriptor, clear its ownership slot, unlock and close it,
then resume the saved continuation. READ starts without a registry lock.
A blocked output consumer therefore does not extend ownership of that
registry flock.

## Scratch-directory and process-group boundaries

Scratch cleanup retains the 2-second process-group observation deadline,
3-second directory deadline, 100,000-entry bounds and 32-level directory
depth bound. The directory owner keeps descriptor custody and checks the
captured identities. It does not follow a replacement symlink, remove a
mounted descendant or silently accept a changed directory identity.

Interrupted file opens, writes and fsync retain their defined retry
behavior. Directory enumeration, rename and raw waitid preserve their
failure results. Unconfirmed process-group visibility, termination or
directory removal remains explicit; it is not converted into successful
cleanup.

## Qualification and activation boundary

Qualification results are recorded separately from this contract and
must identify the exact sources and executable image they exercised.
Relevant component and whole-product evidence covers:

- Request and policy rejection order, typed persistent values, full JSON
  diagnostics and environment/path vectors.
- START and PTY lifecycle, STATUS/READ/CANCEL, original-child capture,
  interrupted or short syscalls and failure cleanup.
- Atomic publication, namespace barriers, Witness-to-Exit byte hashes,
  blocked output and independent registry-lock witnesses.
- Scratch process-group observation, descriptor and directory custody,
  identity changes and bounded cleanup.

A process fixture that observes fixed systemd command arguments does not
establish execution by the actual systemd manager. The manager-visible
entry needs independent real-systemd/DynamicUser qualification, including
the configured policy, workspace and credential bindings, resource and
network restrictions, ProtectProc behavior, cancellation and final cleanup.

Component or product evidence does not imply a complete cold build,
ordinary release, installed source rebuild or live endpoint activation.
Final acceptance binds those stages to the actual package and source
inventory, then verifies the installed manager and separate job transport.
Historical images, failures and comparison oracles remain external
evidence; they do not select the active product.
