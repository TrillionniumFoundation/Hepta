# Complete current MCP ELF packaging

This is a development driver for the actual current HIA job bridge, request
audit and MCP service packers. Its input is the complete 64-role / 62-source
domain in `tools.hia_mcp_author_closure.ROLE_PATHS`. It first independently
admits every complete word64 consumer and every actual classic-ABI bridge,
including all three packers. It then invokes those admitted HIA packers through
the six-argument C ABI and compares every emitted byte with an independent
composition calculation.

Adding this driver and passing its source tests do not establish that the
native packages have been built. A successful actual invocation has status
`CURRENT_MCP_THREE_NATIVE_ELFS_ASSEMBLED_UNEXECUTED`. It means three complete
ELF files were assembled by admitted HIA packers. The services have not been
executed, installed, selected as defaults or cold-qualified by that invocation.

The current service/provider still delegates work through the configured
`python_executable -B -E -s -m hepta.hia_agent_worker` and external controller
roles. The current authoring, admission, process owner and package caller use
Python; template verification uses GNU binutils. ELF assembly therefore does
not close the whole-product HIA-native rewrite. This driver adds no Rust build
or Rust runtime invocation, but does not establish that all service paths are
independent of Rust or other external controller implementations.

## Exact inputs

Run with isolated Python and disabled bytecode. The explicit compiler root
must be the original, unchanged source repository used by the current G3
predecessors. Do not relocate, copy or edit admitted evidence. Original inode
and file-time custody is required; a copied successful report is insufficient.

The manifest is strict JSON with the following keys. Its `consumers` object
must contain all 62 canonical complete `.hepta` paths, with no missing or extra
source. The abbreviated illustration below is not an admissible manifest:

```json
{
  "schema": "hepta.audit.current-mcp-package-inputs.v1",
  "source_root": "/absolute/original/compiler-root",
  "baseline": {"folder": "/absolute/original/cold", "report_sha256": "<actual SHA-256>"},
  "generations": {"folder": "/absolute/original/recursive-bool", "report_sha256": "<actual SHA-256>"},
  "object": {"folder": "/absolute/original/word64-object", "report_sha256": "<actual SHA-256>"},
  "slot_packer": {"folder": "/absolute/original/G3-slot-packer", "report_sha256": "<actual SHA-256>"},
  "consumers": {
    "examples/hia_bootstrap/mcp_job_bridge_packer.hepta": {
      "source_sha256": "<actual complete current source SHA-256>",
      "consumer_folder": "/absolute/original/complete-word64-consumer",
      "consumer_report_sha256": "<actual report.json SHA-256>",
      "bridge_folder": "/absolute/original/actual-classic-bridge",
      "bridge_report_sha256": "<actual bridge.json SHA-256>"
    }
  }
}
```

`slot_packer` is the original current-G3 slot-bridge packer consumer; it is
independent of the three application packers in the 62-source list. All 62
word64 consumers must bind the same explicit complete word64 object origin.
All 62 bridge admissions re-admit that consumer and the G3 slot packer. The
complete 160-call recursive/bool G0/G1/G2/G3 predecessor chain is admitted
through `CurrentG3`; fixed-point and physical-output checks are unchanged.

The command accepts no caller-selected image, partial module, alternate role
map, shortened case list or resource override:

```sh
/absolute/python3.14 -I -B \
  experiments/hia_current_mcp_package/run_current_mcp_package.py \
  --compiler-root /absolute/original/compiler-root \
  --manifest /absolute/inputs.json \
  --manifest-sha256 ACTUAL_64_HEX_SHA256 \
  --output /absolute/fresh/package-evidence
```

Keep CLI logs outside the package evidence directory. The output must be fresh
and outside all admitted source and predecessor directories. The driver emits
`inputs.json`, `lineage.json`, the exact package-driver source map, `package.json`,
three product files and complete per-case owner/physical-output evidence.
The ELF artifacts are created as data files with mode 0600; no target service
is executed. Failure leaves evidence with a HOLD report once preparation has
completed. Failure during initial source admission cannot create a PASS report.

## Composition and original resources

The role order comes directly from the current authors, checked against the
canonical closure. The service embeds the actual bridge and audit ELF outputs
from this invocation and their SHA-256 pins.

| Family | Ordered bodies | Packet magic | Original output bound | Workspace | Native cases |
| --- | ---: | --- | ---: | ---: | ---: |
| Job bridge | 18 | `HIAJBP01` | 8 MiB | 4096 bytes | 4 |
| Request audit | 21 | `HIARAU05` | 16 MiB | 4096 bytes | 27 |
| MCP service | 24 | `HIAMSP03` | 64 MiB | 65536 bytes | 4 |

Each application pack call retains the prior service-candidate profile:
120 wall seconds, 10 CPU seconds, 3 cleanup seconds, 512 MiB address space and
8 MiB stack. The service call allocates its exact complete expected output
extent within the original 64 MiB bound. Bridge and audit retain their full
original 8 MiB and 16 MiB output capacities. Component bodies are at most
1 MiB; embedded bridge and audit service bodies are at most 16 MiB each.

These are application packing resources. Compiler, word64 and classic-bridge
admission retain their existing 20/10/3 process gates and existing 256 MiB
address-space profile. No predecessor threshold or inventory is relaxed.

The earlier implementations reviewed for this protocol were
`tools/build_hia_mcp_job_control_v1_seed.py`,
`tools/build_hia_request_history_public_seed.py` and
`tools/build_hia_mcp_service_session_candidate.py` at
`c9ed04ef54faad28c1873f6e51580af945718c60`. Their historical seed images are
not inputs to this driver. Packet format, full prefix/body reconciliation,
truncated/trailing/wrong-magic controls, and the audit empty/old-version/all
21 empty-role controls are preserved: 35 actual packer calls in total.

## Physical evidence and re-admission

Every call has its own actual `hia_selfhost_process_owner` receipt bound to
the exact request SHA, driver path, isolated command, environment, original
120/3 deadlines and owner implementation SHA. Mutable outputs are read only
after successful owned completion, leader reaping and observed ECHILD.

The native child imports only the standard library. It pins the complete
five-file driver inventory, actual admitted packer bytes and exact packet;
maps the packer RX; checks actual allocation disjointness; and retains guarded
file-backed output and scratch allocations. Full-width RAX must equal the
case's original u32 result. Source, RX, scratch, output tails and refusal
outputs must remain unchanged. The parent independently rechecks guards,
original device/inode/ownership/extent and every physical payload byte.

The positive output must equal the complete patched ELF prefix, every complete
ordered component body and both service-embedded package pins. A length, hash
or success flag alone cannot satisfy this comparison. The checked-in syscall
assembly companions are additionally captured because the predecessor Python
source map does not cover `.S` files.

`package_admission.admit_package(context, folder, report_sha256,
manifest_path, manifest_sha256)` performs a read-only, independent re-admission.
It requires an actual `CurrentG3` object, re-admits all 62 complete consumers
and all 62 classic bridges, regenerates the expected compositions, rechecks
all 35 owned calls and original physical allocations, verifies the three
saved ELF files, and rejects any extra or missing evidence member. It returns
the actual three ELF byte strings, scoped metadata and custody captures.
No image runs during re-admission.

Full bridge admission can temporarily retain many original guarded allocations.
After each independent admission, this driver keeps digest/inode trees for
large consumer and bridge evidence and releases their raw file captures.
Likewise, native-call captures are released after physical reconciliation;
their complete evidence trees are constructed while those captures and the
first native-result observation are still held. Both old captures and the new
tree are rechecked before releasing raw bytes. Mutated audit packets are
generated one at a time. This avoids retaining all 62 bridge case backings or
all 21 full empty-role packets simultaneously. Evidence itself is not deleted.

## Source-only checks

```sh
/absolute/python3.14 -I -B \
  experiments/hia_current_mcp_package/test_current_mcp_package.py \
  --compiler-root /absolute/current/compiler-root
```

These checks exercise manifest and driver-inventory refusals, exact role/order
and composition bytes, service pins, original case coverage and resources,
real small guarded backing files, physical mutation detection and an actual
short Python owner receipt. They neither compile nor execute a HIA image and
never manufacture successful native compilation or package receipts. Passing
them establishes source/protocol checks only; actual 62-source compilation,
classic bridging and the 35 native package calls remain separate gates.

## One preparation scope

The package parent uses a private synchronous preparation scope. It first runs
the original whole CurrentG3 recheck and captures the exact context references,
module registrations, source files, image bytes and complete evidence custody
tables. A scope is tied to one context, process and thread; it cannot be nested,
reused after close, selected by a request, or reconstructed from a receipt.

The object compiler, optional frontend and slot packer still pass their original
complete consumer admissions. Within this one preparation only, their immutable
images and parsed ABI can be reused after the original retained captures are
rechecked. Every caller receives independent ABI metadata. Reads of shared
handoff inputs return the originally retained bytes and must match the original
byte bounds and physical custody, including the original evidence tree. A
self-consistent rewritten report or an equal-byte replacement inode is refused.

Each nested context check validates the complete frozen reference and custody
tables instead of rereading the same baseline/generation history. All unique
consumer and bridge admissions, original request/owner/result comparisons,
guarded backings, native budgets and call counts remain unchanged. The original
whole-context recheck and all retained file/tree checks run before the scope
closes; a closing failure prevents any prepared result from reaching the caller.
Ordinary unscoped APIs keep their full original recheck behavior. No state is
reused between package preparations or native processes.

The additional source controls use actual small files, original FrozenFile and
EvidenceTree checks, changed bytes, equal-byte inode replacement, changed module
and context references, unknown admissions, foreign/closed scopes, ABI mutation
and a failed package closing boundary. Their small context fixture explicitly
does not claim 160 native predecessor calls or a native package result. Native
qualification and any measured performance improvement require fresh,
source-bound original gates.
