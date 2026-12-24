# Installed Word64 workspace through ordinary MCP

This guide describes the explicit `installed-module-m3-word64-workspace-elf-v1` profile. It imports a complete module workspace, obtains whole-Core admission, and emits a linked Linux x86-64 ELF artifact through the installed native module pipeline. The emitted target remains unexecuted.

Source reference: Hepta [`2627fc7363d2bb2da1a1307b8bf2af4e25e4f192`](https://github.com/TrillionniumFoundation/Hepta/commit/2627fc7363d2bb2da1a1307b8bf2af4e25e4f192) with hepta-runtime [`8173c2f99d82a04d2a4c04c63ef3b11a6755f9f8`](https://github.com/TrillionniumFoundation/hepta-runtime/commit/8173c2f99d82a04d2a4c04c63ef3b11a6755f9f8). This is a source-reviewed documentation candidate. It does not attest that an installation or that commit pair has completed independent Word64 qualification. Use the exact installed manifest and original qualification report for that decision.

## 1. Discover the selected domain

The twelve existing MCP tool names remain. The assembly-envelope successor adds one explicit import-format enum and updates the paired catalog identity; a retained older catalog does not gain that format. The selected profile determines the accepted source, ABI, code generation and evidence domain.

| Item | This explicit profile |
| --- | --- |
| Runtime selection | `hia_worker.selfhost_module_profile = installed-module-m3-word64-workspace-elf-v1` |
| Source formats | `core-workspace-json.v1`; the separately qualified successor also admits `hia-asm-workspace.v1` |
| Core workspace schema | `hepta.hia.core-workspace.v1` |
| Assembly envelope schema | `hepta.hia.assembly-workspace-source.v1`, when explicitly advertised |
| Module Core schemas | `hepta.hia.program.v8`, `hepta.hia.program.v9` |
| Target | `x86_64-unknown-linux-gnu` |
| Public entry | `readbuf, mutbuf, mutbuf -> u32`, effects `read`, `write`, `trap` |
| Native owner ABI | Original descriptor's classic six C arguments |
| Output | Canonical linked ELF, `output_kind = executable` |
| Verification | `core_admission` for the exact issued whole Core |
| Public verification / emission identity | `word64_workspace_profile = installed-module-m3-word64-workspace-elf-v1`, `target_triple = x86_64-unknown-linux-gnu`, `object_format = elf`; these are server-issued result fields, not tool input selectors |
| Machine plans | Unavailable in this profile |
| Generated target execution | Unavailable in this profile |
| Evaluate / adopt / rollback / slot invocation | Unavailable in this profile |
| Selection default | Explicit; disabled by default |

`executable` names an output format. It does not grant permission to invoke the generated entry, map arbitrary code, adopt a generation, or activate a production slot. Native compiler and linker processes are part of compilation; they are separate from executing the newly generated target.

The profile currently declares neither independent encoding checking nor Core-to-machine refinement. A proved Core-admission receipt cannot be reported as a proof of the final ELF's behavior, absolute safety, cross-platform correctness, or performance. The module route retains hosted whole-Core verification and host control code.

## 2. Operator binding before Agent use

Runtime accepts this profile only on an explicitly configured operator host, under the current contract, with the exact installed wrapper manifest and its SHA-256. It rejects a simultaneous native-helper bundle or a competing producer/release selection. Keep the selected Word64 wrapper, installed Worker, Runtime binary and source pair bound to their observed identities.

The existing qualification entry is `deploy/qualify_hia_installed_word64_mcp.py`; its `prepare_installation`, `start_mcp`, `workspace_scene` and `lifecycle_scene` implement installation and the ordinary MCP route. `deploy/prepare_hia_installed_word64_compiler.py` provides the `prepare(...)` API used by that qualifier; it is not a standalone installer CLI. The `installed_word64_mcp` step in `.github/workflows/hia-installed-m3.yml` supplies the complete existing invocation and cold-build inputs.

A completed independent qualification writes `inactive-profile-candidate.json` with `status = EXPLICIT_HOST_BINDING_REQUIRED`. It contains the actual `hia_worker` fields except the host alias and binds them to the original report. Its availability is limited to the same observed paths and exact binary. The operator must supply an existing authorized host binding; the candidate does not contain host authority or activate production.

The fragment below documents every selected Worker field. Substitute each angle-bracket value from that exact installation and its observations. Runtime does not resolve these documentation placeholders. `python_executable` is the installed bound Worker launcher used by this route.

```json
{
  "hia_worker": {
    "host": "<existing-operator-host-alias>",
    "python_executable": "<absolute-installed-bound-worker-launcher>",
    "working_directory": "<absolute-installed-worker-working-directory>",
    "state_root": "<absolute-worker-state-root>",
    "artifact_roots": [
      "<absolute-configured-input-artifact-root>"
    ],
    "worker_sha256": "<actual-installed-worker-sha256>",
    "backend_sha256": "<actual-selected-word64-backend-sha256>",
    "catalog_sha256": "<actual-installed-catalog-sha256>",
    "timeout_seconds": 120,
    "memory_max_bytes": 1073741824,
    "selfhost_module_profile": "installed-module-m3-word64-workspace-elf-v1",
    "selfhost_compiler_manifest": "<absolute-independent-word64-wrapper-manifest>",
    "selfhost_compiler_sha256": "<actual-wrapper-manifest-sha256>"
  }
}
```

Obtain the three discovery identities from the actual installed launcher with this explicit selection. The selected Word64 backend identity differs from the ordinary default backend identity. A source-pair metadata observation of the default Worker does not supply the selected backend pin. The qualifier requires the selected Worker and catalog to match the installed wheel and independently observes the selected backend.

The host's SSH target, permitted paths, execution policy and launcher prefix remain administrator configuration. This `hia_worker` fragment does not configure those permissions. Do not add another producer or native-helper selection to make the profile appear available.

## 3. Complete Agent call sequence

Use server-issued references throughout. Artifact references contain issued identities, SHA-256 and URI; profile references contain issued identities and SHA-256. Do not derive a URI, invent an ID, or carry references from another installation or context.

The schema-checked reference client already exists in `tools/hia_agent_native_qualification.py`. The following integration example uses that existing `ToolClient` and `Session`. Supply `call(tool, arguments)` from the ordinary MCP transport, `journal(event)` from a durable intent/response journal, `catalog_path` for the exact installed twelve-tool catalog, and one stable unique `run_key` for this attempt. `workspace_text` is the complete JSON in section 4. These are integration inputs, not an alternative compiler or transport.

`call` returns the HIA application envelope after MCP transport decoding. `ToolClient` validates its input/output schemas, retains the original request and response, and requires `status = completed`. For an accepted, unknown, lost or interrupted response, preserve the original request key, body and operation/job identity and reconcile that original operation through its supported owner. Do not restart the example or allocate a replacement request key to assume that an effect did not happen.

```python
import json
from tools.hia_agent_native_qualification import ToolClient, Session

# Caller-supplied integration inputs:
# call, journal, catalog_path, run_key, workspace_text.
client = ToolClient(call, catalog_path=catalog_path, journal=journal)
session = Session(client, prefix=run_key)
manifest = session.manifest
profiles = session.profiles

# Preserve all complete issued profile values and their source references.
issued = {
    name: session.read_json(manifest["profile_manifests"][name])
    for name in ("compiler", "target", "backend", "validation", "lowering", "plan")
}
backend = issued["backend"]
validation = issued["validation"]
target = issued["target"]
capabilities = manifest["selected_capabilities"]
profile = "installed-module-m3-word64-workspace-elf-v1"

def require(condition, message):
    if not condition:
        raise ValueError(message)

require(
    backend["profile"] == profile
    and backend["candidate_import_format"] == "core-workspace-json.v1"
    and backend["core_schemas"] == [
        "hepta.hia.program.v8", "hepta.hia.program.v9"
    ]
    and backend["output_kinds"] == ["executable"]
    and backend["codegen_kinds"] == ["canonical"]
    and backend["target_execution_enabled"] is False
    and backend["machine_plans"] is False,
    "Selected backend is outside this guide",
)
require(
    target["triple"] == "x86_64-unknown-linux-gnu"
    and target["compile_only"] is True
    and target["target_execution_enabled"] is False,
    "Selected target is outside this guide",
)
require(
    validation["supported_claims"] == ["core_admission"]
    and validation["supported_subjects"] == ["core"]
    and capabilities["frontend"]["source_formats"] in (
        ["core-workspace-json.v1"],
        ["core-workspace-json.v1", "hia-asm-workspace.v1"],
    )
    and capabilities["execution"]["selected_profile_permits_target_execution"] is False,
    "Selected admission or execution domain differs",
)

examples = session.read_json(manifest["resources"]["examples"])
require(
    examples["workspace"]["schema"] == "hepta.hia.core-workspace.v1"
    and len(examples["workspace"]["modules"]) == 2,
    "Complete discovery example is missing",
)
workspace = json.loads(workspace_text)

# This explicit compile-only objective avoids the general client's default
# encoding-check claim, which this profile does not support.
workload = {
    "schema": "hepta.hia.agent.compile-only-workload.v1",
    "entry": "entry",
}
objective = {
    "schema": "hepta.hia.agent.objective.v1",
    "metric": "artifact_bytes",
    "required_claims": ["core_admission"],
    "allow_unchanged": True,
    "min_improvement_ratio": 0.0,
    "require_net_benefit": False,
}
session.freeze(workload, objective=objective)
source = session.artifact(workspace)
imported = client.result(
    "hia_candidate",
    session.arguments(change={
        "kind": "import",
        "format": "core-workspace-json.v1",
        "source": source,
    }),
)
require(
    imported["core_admitted"] is True
    and imported["behavior_equivalence_proved"] is False
    and imported["base_program"] is None
    and imported["adopted"] is False,
    "Candidate changed the Core-admission claim",
)
candidate = imported["candidate"]

verified = session.verify(candidate, subject={"kind": "core"},
                          claims=["core_admission"])
require(
    len(verified["checks"]) == 1
    and verified["checks"][0]["claim"] == "core_admission"
    and verified["checks"][0]["status"] == "proved"
    and verified["target_triple"] == "x86_64-unknown-linux-gnu"
    and verified["object_format"] == "elf"
    and verified["word64_workspace_profile"] == profile
    and verified["adopted"] is False,
    "Original Core-admission result differs",
)

require(len(session.discovery["backend_profiles"]) == 1,
        "Resolve the exact issued selected backend before emission")
emitted = session.emit(
    candidate,
    receipts=[verified["verification_receipt"]],
    codegen={"kind": "canonical", "lowering_profile": profiles["lowering"]},
    kind="executable",
)
require(
    emitted["codegen_backend"] == "hia-native-installed-m3-word64-workspace"
    and emitted["linker_used"] is True
    and emitted["word64_workspace_profile"] == profile
    and emitted["target_triple"] == "x86_64-unknown-linux-gnu"
    and emitted["object_format"] == "elf"
    and emitted["llvm_codegen_used"] is False
    and emitted["external_assembler_used"] is False
    and emitted["native_execution_observed"] is False
    and emitted["adopted"] is False,
    "Original linked-ELF emission result differs",
)

build = session.read_json(emitted["build_receipt"])
require(
    build["candidate"] == candidate
    and build["context"] == session.context
    and build["native_artifact"] == emitted["native_artifact"]
    and build["machine_refinement_proved"] is False
    and build["native_execution_observed"] is False
    and build["adopted"] is False,
    "Retained build receipt changed its subject or proof scope",
)
evidence = {
    "manifest": session.discovery["manifest"],
    "profile_manifests": manifest["profile_manifests"],
    "context": session.context,
    "source": source,
    "candidate": candidate,
    "verification_receipt": verified["verification_receipt"],
    "native_artifact": emitted["native_artifact"],
    "build_receipt": emitted["build_receipt"],
}
# Persist evidence together with the journal and all issued profile values.
# Optional image reading uses session.read(emitted["native_artifact"]) when
# it fits the public single-artifact bound.
# No target invocation or production state transition follows here.
```

The reference client's `hia_read` loop requests pages of at most 65,536 bytes, requires the exact same issued artifact on every page, supports UTF-8 and base64 pages, rejects repeated/nonadvancing cursors, bounds one accumulated public artifact to 8 MiB, and checks the SHA-256 of the complete concatenated bytes. An Agent using another MCP SDK must preserve these checks. For larger source input, use the discovered `hia_artifact` path-capture contract with its configured root, expected digest and byte bound. This complete two-module example fits inline UTF-8 input.

The reference `Session.freeze` constructs the exact accounting declarations below. They are declarations for a compile-only example, not measurements of model costs or evidence of NDU net benefit. Replace them with measured model/search/failed-attempt costs before making profitability claims.

```json
{
  "cost_policy": {
    "schema": "hepta.hia.agent.cost-policy.v1",
    "external_costs": {
      "model_tokens": null,
      "model_wall_ns": null,
      "discovery_wall_ns": null
    },
    "external_costs_complete": false,
    "expected_invocations": "0"
  },
  "budget": {
    "max_candidates": 128,
    "max_model_tokens": 0,
    "max_total_wall_ms": 600000,
    "max_native_wall_ms": 10000,
    "max_memory_bytes": "536870912",
    "cost_policy": "<issued-cost-policy-artifact-reference>"
  }
}
```

For other SDKs, the exact request mapping is:

| Tool | Required request data |
| --- | --- |
| `hia_describe` | `section: manifest` |
| `hia_read` | Actual `catalog_sha256`, issued `artifact`, bounded `max_bytes`; only the returned continuation `cursor` |
| `hia_artifact` | Actual catalog/key, issued artifact profile, `source: {kind: utf8, text: complete JSON text}` |
| `hia_context` | Actual catalog/key, issued compiler/target profiles, `baseline_program: null`, workload/objective references and complete budget |
| `hia_candidate` | Actual catalog/key/context, `change: {kind: import, format: core-workspace-json.v1, source: issued workspace artifact}` |
| `hia_verify` | Actual catalog/key/context/candidate, `base_program: null`, issued validation profile, `subject: {kind: core}`, `claims: [core_admission]` |
| `hia_emit` | Actual catalog/key/context/candidate, issued backend profile, `output_kind: executable`, `codegen: {kind: canonical, lowering_profile: issued lowering profile}`, original Core verification receipt |

The request-construction example has not been executed as a new acceptance test. It uses the existing reference client and the source-defined two-module qualification flow. Installation qualification still requires the original complete qualifier.

## 4. Complete two-module input

Use this complete document as `workspace_text`, or read the current installation's issued `manifest.resources.examples` artifact and serialize its `workspace` field. This example was extracted from `discovery_examples()` as data without executing project code.

`entry: app` selects the entry module; the workload's `entry: entry` selects its exported function. Module `app` explicitly imports `word.copy_word` under alias `copy_word`. Both signatures and effects are explicit. The intended program reads one little-endian 64-bit word, writes it to `target` in little-endian form and to `result` in big-endian form, then returns 8. Buffer validity and borrowed-entry assumptions belong to the declared Core and ABI domain. This guide does not observe execution of that behavior.

```json
{
  "schema": "hepta.hia.core-workspace.v1",
  "entry": "app",
  "modules": [
    {
      "core": {
        "schema": "hepta.hia.program.v9",
        "module": "app",
        "functions": [
          {
            "name": "entry",
            "params": [
              {
                "name": "source",
                "type": "readbuf"
              },
              {
                "name": "target",
                "type": "mutbuf"
              },
              {
                "name": "result",
                "type": "mutbuf"
              }
            ],
            "returns": [
              "u32"
            ],
            "effects": [
              "read",
              "write",
              "trap"
            ],
            "entry": "start",
            "blocks": [
              {
                "id": "start",
                "params": [
                  {
                    "name": "source",
                    "type": "readbuf"
                  },
                  {
                    "name": "target",
                    "type": "mutbuf"
                  },
                  {
                    "name": "result",
                    "type": "mutbuf"
                  }
                ],
                "ops": [
                  {
                    "op": "call",
                    "args": [
                      "source",
                      "target",
                      "result"
                    ],
                    "out": [
                      {
                        "name": "copied",
                        "type": "u32"
                      }
                    ],
                    "attrs": {
                      "function": "copy_word"
                    }
                  }
                ],
                "term": {
                  "op": "ret",
                  "values": [
                    "copied"
                  ]
                }
              }
            ]
          }
        ]
      },
      "imports": [
        {
          "alias": "copy_word",
          "module": "word",
          "symbol": "copy_word"
        }
      ],
      "exports": [
        "entry"
      ]
    },
    {
      "core": {
        "schema": "hepta.hia.program.v9",
        "module": "word",
        "functions": [
          {
            "name": "copy_word",
            "params": [
              {
                "name": "source",
                "type": "readbuf"
              },
              {
                "name": "target",
                "type": "mutbuf"
              },
              {
                "name": "result",
                "type": "mutbuf"
              }
            ],
            "returns": [
              "u32"
            ],
            "effects": [
              "read",
              "write",
              "trap"
            ],
            "entry": "start",
            "blocks": [
              {
                "id": "start",
                "params": [
                  {
                    "name": "source",
                    "type": "readbuf"
                  },
                  {
                    "name": "target",
                    "type": "mutbuf"
                  },
                  {
                    "name": "result",
                    "type": "mutbuf"
                  }
                ],
                "ops": [
                  {
                    "op": "const",
                    "args": [],
                    "out": [
                      {
                        "name": "zero",
                        "type": "usize"
                      }
                    ],
                    "attrs": {
                      "value": 0
                    }
                  },
                  {
                    "op": "buffer.load.u64.le",
                    "args": [
                      "source",
                      "zero"
                    ],
                    "out": [
                      {
                        "name": "word",
                        "type": "u64"
                      }
                    ],
                    "attrs": {}
                  },
                  {
                    "op": "buffer.store.u64.le",
                    "args": [
                      "target",
                      "zero",
                      "word"
                    ],
                    "out": [],
                    "attrs": {}
                  },
                  {
                    "op": "buffer.store.u64.be",
                    "args": [
                      "result",
                      "zero",
                      "word"
                    ],
                    "out": [],
                    "attrs": {}
                  },
                  {
                    "op": "const",
                    "args": [],
                    "out": [
                      {
                        "name": "copied",
                        "type": "u32"
                      }
                    ],
                    "attrs": {
                      "value": 8
                    }
                  }
                ],
                "term": {
                  "op": "ret",
                  "values": [
                    "copied"
                  ]
                }
              }
            ]
          }
        ]
      },
      "imports": [],
      "exports": [
        "copy_word"
      ]
    }
  ]
}
```

## 5. Core-input native calls and retained evidence

| Completed public call for this two-module example | Native calls expected by the existing qualifier | Remaining semantic check |
| --- | --- | --- |
| `hia_candidate` | 1 graph call | Original hosted whole-Core verifier after graph resolution |
| `hia_verify` | 1 fresh graph call | Original hosted whole-Core verifier on the issued subject |
| `hia_emit` | 6: graph 1 + frontend 2 + object producer 2 + linker 1 | Fresh compiled graph Core must equal the exact issued Core; original Core receipt is rechecked |

The counts above are the actual qualifier's source-defined expectations, not measured results from this document. `hia_verify` does not invoke all compiler roles or prove final machine-code safety. Complete original protocol values, ownership records and process outputs remain retained separately; a digest alone does not replace them.

The build receipt binds the candidate, context, selected installation, original emit request, canonical code generation, Core receipts and native artifact. It retains the compiler/linker originals and does not substitute a scalar zero-argument function for the borrowed entry. A successful ELF emission is not a machine-refinement theorem.

| Bounded object | Current independent limit and meaning |
| --- | --- |
| One complete retained protocol-record file | 8 MiB read bound; complete protocol values remain available |
| One public artifact read through the original `Session.read` | 8 MiB accumulated byte bound; pages are at most 65,536 bytes |
| Each artifact chunk for logical native originals | At most 1 MiB; a logical original can exceed 8 MiB and is reassembled from every issued chunk |
| All logical original files in one operation | At most 64 MiB aggregate; guarded backing files and duplicate captures count; full inventory required |
| The qualifier's `report.json` itself | Independent 64 MiB bound |

Preserve failed and rejected attempts alongside successful ones. The 64 MiB operation-originals budget and the 64 MiB report budget apply to different objects. The `workspace_modules = 64` value is a graph-syntax upper bound; it does not assert that every 64-module program fits the process, capture or report budgets. This guide uses two modules. Larger useful workloads require observation under the actual unchanged limits.

## 6. Native v2 authoring and this workspace format

HIA already has native v2 frontend implementations. The default public assembly frontend is hosted; an explicitly pinned native assembly Core frontend accepts `hia-asm.v1` and `hia-asm.v2`, returns Core with native position records, and then uses independent whole-program Core admission. A separate source-built native stdio route performs bounded v2-to-v1 expansion followed by the primitive v8/v9 native compiler without a Python runtime. See [`HIA_ASSEMBLY_CORE_NATIVE.md`](HIA_ASSEMBLY_CORE_NATIVE.md), [`HIA_AGENT_STDIO_NATIVE.md`](HIA_AGENT_STDIO_NATIVE.md), and [`HIA_AGENT_ASSEMBLY.md`](HIA_AGENT_ASSEMBLY.md).

The original installed route consumes `core-workspace-json.v1`. The ordinary-MCP assembly successor described in section 10 additionally accepts a closed `hia-asm-workspace.v1` envelope. It uses the assembly-core component already bound by the original installed M3 payload, inside the same fresh bounded child as graph admission. Every module produces original Core and position bytes before the original graph resolves imports and the hosted verifier admits the whole Core. The public entry ABI and target remain unchanged.

The Word64 Worker still has an empty ambient native-helper selection. The source artifact cannot choose a manifest, image, owner, target or budget. The frontend's manifest, source and image hashes come from the actual selected installation and are retained with both the original envelope and the separate derived workspace. The single 20-second native-stage and 3-second cleanup bounds cover the complete module sequence and graph call; they are not restarted for each module.

The upstream Python API in section 9 remains available as a separate authoring interface. Its representation result alone is not a graph, Core or native-process admission. The integrated MCP route retains full guarded output and scratch backings for every actual frontend call, applies the original 64 MiB aggregate capture limit, and independently rechecks the source-to-derived-workspace relation on candidate replay, verification and emission. Neither route uses hosted assembly expansion as a fallback. This document describes prepared source; acceptance still requires the new source pair's original complete qualifier.

## 7. Acceptance and recovery

Installed acceptance must originate from the existing independent `installed_word64_mcp` qualifier against the same cold-built/installable source pair. Its source contains complete discovery, two-module candidate/Core verification/emission, retained originals and lifecycle recovery scenes. A source review, default Worker metadata observation, earlier M3 qualification or older native frontend test result cannot replace that actual selected-profile result.

A separate older M3 qualification of Runtime `8173c2f99d82a04d2a4c04c63ef3b11a6755f9f8` with Hepta `2627fc7363d2bb2da1a1307b8bf2af4e25e4f192` completed all 43 original job steps successfully, including 19 generation stages/175 calls, the explicit installation and Core interruption/recovery stages, and actual Rust MCP over SSH with restart replay. Its profile is `module-built-classic-v9-generational-native-core-object-development-v1`; it produces objects and does not establish execution of those generated objects or qualify the new installed Word64 profile. See the [original successful job](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/51431626908/job/158925768565).

Read the original qualifier status, cleanup result, source-before/source-after identities, individual scene outcomes, retained originals and report digest. `inactive-profile-candidate.json` is written only after the qualifier's complete independent PASS path. It still requires explicit host binding and leaves generated-target execution and production activation false.

For an interrupted tool or process, retain the exact original operation identity and request body before recovery. Observe the original owner/status and retained output. A disconnected client does not establish that compilation stopped, and a replacement request key is a new attempt. The existing qualifier's lifecycle scenes exercise this route; this guide adds no second recovery or target-execution path.

## 8. Implementation map

| Responsibility | Fixed source |
| --- | --- |
| Runtime provider | [src/mcp/hia_provider.rs](https://github.com/TrillionniumFoundation/hepta-runtime/blob/8173c2f99d82a04d2a4c04c63ef3b11a6755f9f8/src/mcp/hia_provider.rs) |
| Wrapper preparation | [deploy/prepare_hia_installed_word64_compiler.py](https://github.com/TrillionniumFoundation/hepta-runtime/blob/8173c2f99d82a04d2a4c04c63ef3b11a6755f9f8/deploy/prepare_hia_installed_word64_compiler.py) |
| Bound Worker entry | [deploy/hia_installed_worker_entry.py](https://github.com/TrillionniumFoundation/hepta-runtime/blob/8173c2f99d82a04d2a4c04c63ef3b11a6755f9f8/deploy/hia_installed_worker_entry.py) |
| Independent qualification | [deploy/qualify_hia_installed_word64_mcp.py](https://github.com/TrillionniumFoundation/hepta-runtime/blob/8173c2f99d82a04d2a4c04c63ef3b11a6755f9f8/deploy/qualify_hia_installed_word64_mcp.py) |
| Original CI entry | [.github/workflows/hia-installed-m3.yml](https://github.com/TrillionniumFoundation/hepta-runtime/blob/8173c2f99d82a04d2a4c04c63ef3b11a6755f9f8/.github/workflows/hia-installed-m3.yml) |
| Profiles, complete example and operations | [hepta/hia_installed_word64_workspace_agent.py](https://github.com/TrillionniumFoundation/Hepta/blob/2627fc7363d2bb2da1a1307b8bf2af4e25e4f192/hepta/hia_installed_word64_workspace_agent.py) |
| Explicit installed selection | [hepta/hia_installed_word64_workspace_selection.py](https://github.com/TrillionniumFoundation/Hepta/blob/2627fc7363d2bb2da1a1307b8bf2af4e25e4f192/hepta/hia_installed_word64_workspace_selection.py) |
| Tool client and paged reading | [tools/hia_agent_native_qualification.py](https://github.com/TrillionniumFoundation/Hepta/blob/2627fc7363d2bb2da1a1307b8bf2af4e25e4f192/tools/hia_agent_native_qualification.py) |
| Twelve-tool schema | [docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json](https://github.com/TrillionniumFoundation/Hepta/blob/2627fc7363d2bb2da1a1307b8bf2af4e25e4f192/docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json) |
| Native v2 declarations | [hepta/hia_assembly_native_profile.py](https://github.com/TrillionniumFoundation/Hepta/blob/2627fc7363d2bb2da1a1307b8bf2af4e25e4f192/hepta/hia_assembly_native_profile.py) |


## 9. Explicit upstream native text representation API (separate P1 candidate)

This section describes the separate upstream representation API. An installation must contain and qualify its reviewed sources before use. The API adds no tool or automatic selection; the ordinary-MCP envelope route is specified separately in section 10. The explicit Python entry remains:

`hepta.hia_assembly_workspace_native.represent_assembly_workspace`

An Agent using this separate upstream mode submits its resulting `core-workspace-json.v1` bytes to the Word64 tool flow. An installation advertising the new assembly-envelope format can instead use section 10 without constructing a frontend in the Agent process. The discovery increment publishes `assembly_workspace_authoring` and `installed_word64_workspace_guide` as ordinary issued resources. Read the manifest through `hia_describe` and follow their exact references with paged `hia_read`; the `language`, `backend` and `examples` sections also return both references. The descriptor names the callable and input records, lists the independently supplied producer pins, and states whether this Worker is an explicitly selected Word64 consumer. Reading it does not select or install a frontend.

### Operator-owned producer input

The caller supplies an already installed `NativeAssemblyCoreFrontend` and the independently observed loader identity with exactly `manifest_sha256`, `source_sha256` and `image_sha256` fields. All are lowercase SHA-256 values from the actual producer installation. A source module cannot select a manifest, inject executable bytes or fill these fields on the operator's behalf.

Use an upstream process with the explicitly qualified assembly frontend. Do not add the assembly helper to the Word64 Worker's exclusive helper configuration, change its selectors, clear its environment, or infer that the two owners are interchangeable. This adapter neither reads those selectors nor edits them. The existing loader still owns manifest/source/image admission, and the adapter compares its actual captured identity before and after every translation.

The example below has explicit caller inputs named `frontend_manifest` and `frontend_identity_json`; they are not literal paths or digest placeholders that a fresh Agent should guess. The former names the operator-admitted installation, while the latter contains the complete independently observed identity JSON bytes. The existing installation workflow must supply them.

### Complete two-module v2 input and API call

```python
from hepta.hia_assembly_core_native import installed_frontend
from hepta.hia_assembly_workspace_native import (
    AssemblyModuleSource, AssemblyWorkspaceRejected,
    represent_assembly_workspace,
)

# Caller-supplied operator inputs:
# frontend_manifest: str
# frontend_identity_json: bytes containing the actual three captured loader pins.
# Construct and admit this owner outside the selected Word64 Worker.
frontend = installed_frontend(frontend_manifest)

app_source = b"""hia-asm.v2 hepta.hia.program.v9 app
fn entry(source:readbuf,target:mutbuf,result:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(*)
  copied:u32 = call copy_word(source,target,result)
  ret(copied)
end
"""
word_source = b"""hia-asm.v2 hepta.hia.program.v9 word
fn copy_word(source:readbuf,target:mutbuf,result:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(*)
  zero:usize = const 0
  word:u64 = buffer.load.u64.le(source,zero)
  _ = buffer.store.u64.le(target,zero,word)
  _ = buffer.store.u64.be(result,zero,word)
  copied:u32 = const 8
  ret(copied)
end
"""

inputs = (
    AssemblyModuleSource(
        namespace="app",
        source_format="hia-asm.v2",
        core_schema="hepta.hia.program.v9",
        source_name="app.hepta",
        source=app_source,
        imports_json=b'[{"alias":"copy_word","module":"word","symbol":"copy_word"}]',
        exports_json=b'["entry"]',
    ),
    AssemblyModuleSource(
        namespace="word",
        source_format="hia-asm.v2",
        core_schema="hepta.hia.program.v9",
        source_name="word.hepta",
        source=word_source,
        imports_json=b"[]",
        exports_json=b'["copy_word"]',
    ),
)

try:
    represented = represent_assembly_workspace(
        inputs,
        entry_module="app",
        entry="entry",
        target="x86_64-unknown-linux-gnu",
        frontend=frontend,
        expected_producer=frontend_identity_json,
    )
except AssemblyWorkspaceRejected as refusal:
    # The caller retains refusal.submitted and refusal.captures as originals.
    # A partially returned module sequence is not a successful workspace.
    raise

# Complete bytes for the existing Session candidate flow in section 3.
# Retain represented.modules, facts, budgets_json and manifest_json separately.
workspace_text = represented.workspace.decode("utf-8")
```

This creates the same two-module workspace document shown in section 4, subject to the actual frontend returning the expected representation and the unchanged structural profile checks. The actual native controls compare it to that complete document; the candidate has not claimed a test result. Follow section 3 using `workspace_text` and the installation's issued source/target/objective profiles. The adapter call itself does not call `hia_candidate`, `hia_verify` or `hia_emit`. Each remains required, with its original authority and failure handling. The two-module upstream representation sequence calls the existing assembly frontend once per module. Those two upstream representation calls are separate from the graph/compiler-role counts in section 5; they do not change that qualifier's expected 1, 1 and 6 calls or supply its retained process originals.

### Preserved evidence and admission boundary

`represented.modules` retains each exact submitted source record, native Core bytes, all original fixed position-record bytes, and the producer identities captured around its translation. The returned manifest pins those originals and names the existing output source format. It reports `REPRESENTED_PENDING_GRAPH_AND_CORE_ADMISSION`. Position protocol and byte spans are checked; completeness against an admitted whole-Core source-map inventory is not claimed. On refusal, the exception retains completed and incomplete attempts, including the original failed module source and any returned bytes.

The explicit reference JSON path shares the existing strict scanner and bounded serializer. It does not enter the ambient selected JSON decoder, wire owner or composed Core intake. Default runtime decoding remains unchanged. The adapter reuses the original Word64 framing, function type/effect inventory, visibility, fixed public entry ABI and capacity checks. Resolving imports, checking all Core instructions and ownership, and comparing compiled Core still belong to the later selected graph/verifier/compiler stages.

The current Word64 profile only represents the public `(readbuf, mutbuf, mutbuf) -> u32` entry with `read/write/trap` effects on Linux x86-64. Internal function results remain the existing scalar subset. The adapter refuses all `return_loans` fields, borrowed results, independent typed consumer import contracts, alias renaming, mixed Core versions and text-level ABI exports that would be confused with module visibility. Those module-interface upgrades remain open work. A broader typed interface wrapper elsewhere in the repository does not make those forms legal for this installed profile.

The adapter's 64 MiB bound counts retained byte fields, including original source/Core/position records and returned representation evidence. It first checks the exact immutable module records and counts source/import/export byte lengths across the complete submission before decoding any module's visibility JSON; no large concatenated buffer is created. It reserves the existing frontend's worst-case output and position extent before each native call, so some otherwise valid large source files are deliberately refused. This is a separate bound from the Word64 operation-originals and qualifier-report limits in section 5. It is not a hard process memory limit, a wall-time deadline, proof of maximum useful module count or a native-process custody receipt. The producer is trusted in-process native code.

### Required next integration and acceptance

The prepared source gate explicitly runs 37 representation controls using a model producer. The existing native assembly fixture gains four actual frontend controls while retaining its original ten tests and cold-build requirements; the gate expects all fourteen with no skipped tests. Three additional controls in the existing tool-discovery module check full describe/read discovery followed by calling the advertised Python API with an explicit model owner, refusal to construct a producer during discovery, and the original source/package identity binding. These are source-declared controls until the original CI executes them. A successful model call would remain a model result, not a native producer observation.

Before adoption, derive every changed catalog, schema, author-source and language projection through its original reviewed generation path, regenerate the complete support document, observe a fresh Worker identity, pair the actual Runtime/SDK/catalog resources, and complete the original source/native and installed-profile gates. The unchanged Word64 protocol, transport, pipeline and their eight generated sources do not require a new workspace_sources receipt merely because this upstream caller changes. A generator that invokes verification, assembly or native code belongs to that reviewed execution gate; a --check-looking argument does not make it metadata-only. None of those artifacts is replaced by a hand-written digest or by this example.

The existing authoring resource continues to describe this Python API. Its `current_worker.ordinary_MCP_workspace_import` field is null for an unselected Worker and describes the separately bound envelope route for the selected successor. The older `direct_v2_input_to_word64_worker` flag remains false: a bare single-module `hia-asm.v2` import is not this explicit multimodule envelope. The guide remains in `DISCOVERY_FILES`, the source-distribution manifest and the selfhost roster. The new installed assembly helper is included in both package and native-owner implementation inventories; its model controls are retained explicitly. These source changes require fresh support, Worker and paired-catalog observations. Discovery does not qualify the installation.


## 10. Ordinary MCP assembly-envelope successor

This source candidate is based on Hepta `6529f1f8b326b28324d5dc81c07f7dd7f2641c60` and Runtime `540f32bf7176ac030dc685a383d08dc3323bbaa8`. Those baselines do not themselves contain this new route. The final installation must provide its actual successor source pair, generated catalog and independent qualification. No digest in this guide substitutes for those observations.

Use the same twelve tools and selected Word64 profile. The complete input is one UTF-8 JSON artifact:

| Object | Closed fields |
| --- | --- |
| Envelope | `schema`, `entry_module`, `modules` |
| Each module | `namespace`, `source_format`, `core_schema`, `source_name`, `source_utf8`, `imports`, `exports` |
| Each import | `alias`, `module`, `symbol`, with `alias == symbol` |
| Each export | One public symbol string |

The envelope schema is `hepta.hia.assembly-workspace-source.v1`. Module formats are explicit `hia-asm.v1` or `hia-asm.v2`; all modules select the same `hepta.hia.program.v8` or `hepta.hia.program.v9` Core version. The original text, including CRLF and non-ASCII source labels, is retained. The complete issued `examples.assembly_workspace` value contains both modules from section 9, their real visibility records and the `app` entry namespace. There is no caller-supplied image, manifest, budget or target field.

The following complete client sequence consumes that issued example. Its caller-supplied integration inputs are the same `call`, `journal`, `catalog_path` and stable unique `run_key` as section 3. It creates exactly one context. Keep each mutating argument dictionary and its original request key before sending it.

```python
import json
from hashlib import sha256
from tools.hia_agent_native_qualification import ToolClient, Session

def require(condition, message):
    if not condition:
        raise ValueError(message)

client = ToolClient(call, catalog_path=catalog_path, journal=journal)
session = Session(client, prefix=run_key)
manifest, profiles = session.manifest, session.profiles
backend = session.read_json(manifest["profile_manifests"]["backend"])
examples = session.read_json(manifest["resources"]["examples"])
require(
    backend["profile"] == "installed-module-m3-word64-workspace-elf-v1"
    and backend["candidate_import_formats"] == [
        "core-workspace-json.v1", "hia-asm-workspace.v1"
    ]
    and manifest["selected_capabilities"]["frontend"]["source_formats"]
        == backend["candidate_import_formats"]
    and backend["target_execution_enabled"] is False,
    "This installation does not select the assembly-envelope route",
)
envelope = examples["assembly_workspace"]
require(
    envelope["schema"] == "hepta.hia.assembly-workspace-source.v1"
    and envelope["entry_module"] == "app"
    and len(envelope["modules"]) == 2
    and examples["examples_admitted_or_executed"] is False,
    "Complete unadmitted assembly example is missing",
)
session.freeze(
    {"schema": "hepta.hia.agent.compile-only-workload.v1", "entry": "entry"},
    objective={
        "schema": "hepta.hia.agent.objective.v1",
        "metric": "artifact_bytes", "required_claims": ["core_admission"],
        "allow_unchanged": True, "min_improvement_ratio": 0.0,
        "require_net_benefit": False,
    },
)
# Session.artifact preserves a supplied string; it does not normalize this JSON.
source_text = json.dumps(envelope, ensure_ascii=False, indent=2) + "\n"
source_raw = source_text.encode("utf-8")
source = session.artifact(source_text)
require(source["sha256"] == sha256(source_raw).hexdigest(),
        "Issued source does not bind the complete uploaded envelope bytes")
arguments = session.arguments(change={
    "kind": "import", "format": "hia-asm-workspace.v1", "source": source,
})
imported = client.result("hia_candidate", arguments)
require(
    imported["core_admitted"] is True
    and imported["behavior_equivalence_proved"] is False
    and imported["base_program"] is None and imported["adopted"] is False,
    "Candidate exceeded its admission scope",
)
# Replay the exact original request; do not construct a replacement key.
require(client.result("hia_candidate", arguments) == imported,
        "Original candidate replay changed its issued result")

diagnostic = session.read_json(imported["diagnostics"])
relation = diagnostic["assembly_derived_relation"]
require(
    relation["schema"]
        == "hepta.hia.agent.installed-word64-assembly-derived-relation.v1"
    and relation["source_format"] == "hia-asm-workspace.v1"
    and relation["source"] == source
    and relation["source_sha256"] == source["sha256"]
    and relation["assembly_graph_receipt"] == diagnostic["graph_receipt"]
    and relation["assembly_producer"]
        == backend["assembly_workspace_frontend"]["producer"],
    "Retained relation names another source, installation or original owner",
)
workspace_raw = session.read(relation["workspace"])
require(
    sha256(workspace_raw).hexdigest() == relation["workspace_sha256"]
    and json.loads(workspace_raw)["schema"] == "hepta.hia.core-workspace.v1",
    "Derived workspace bytes differ from the retained native representation",
)
binding = session.read_json(diagnostic["word64_workspace_binding"])
candidate = imported["candidate"]
require(
    binding["schema"] == "hepta.hia.agent.installed-word64-assembly-binding.v1"
    and binding["source"] == source
    and binding["workspace"] == relation["workspace"]
    and binding["canonical_core_sha256"] == candidate["sha256"]
    and binding["target_executed"] is False
    and binding["independent_refinement_proved"] is False,
    "Candidate binding lost its exact source-to-workspace relation",
)
verified = session.verify(candidate, subject={"kind": "core"},
                          claims=["core_admission"])
require(
    len(verified["checks"]) == 1
    and verified["checks"][0]["claim"] == "core_admission"
    and verified["checks"][0]["status"] == "proved"
    and verified["target_triple"] == "x86_64-unknown-linux-gnu"
    and verified["object_format"] == "elf"
    and verified["word64_workspace_profile"]
        == "installed-module-m3-word64-workspace-elf-v1",
    "Fresh Core-only verification differs",
)
emitted = session.emit(candidate,
    receipts=[verified["verification_receipt"]],
    codegen={"kind": "canonical", "lowering_profile": profiles["lowering"]},
    kind="executable")
require(
    emitted["codegen_backend"] == "hia-native-installed-m3-word64-workspace"
    and emitted["linker_used"] is True
    and emitted["word64_workspace_profile"]
        == "installed-module-m3-word64-workspace-elf-v1"
    and emitted["target_triple"] == "x86_64-unknown-linux-gnu"
    and emitted["object_format"] == "elf"
    and emitted["native_execution_observed"] is False
    and emitted["adopted"] is False,
    "Emission changed the original compile-only domain",
)
evidence = {
    "context": session.context, "original_candidate_arguments": arguments,
    "source": source, "candidate": candidate, "diagnostics": imported["diagnostics"],
    "assembly_derived_relation": relation,
    "verification_receipt": verified["verification_receipt"],
    "native_artifact": emitted["native_artifact"],
    "build_receipt": emitted["build_receipt"],
}
# Persist these references with all original request/response and owner records.
```

For this two-module envelope, the candidate operation is `assembly_graph_admit`: two actual assembly frontend entries followed by one original graph entry. Its returned count is three. Fresh Core verification still performs one separate `graph_admit`; emission still performs the original six-entry `full_compile` and requires exact equality to the issued canonical Core. The original Core-input qualification retains its independent 1 + 1 + 6 expectations. Successful execution of either scene cannot replace the other.

The retained assembly result contains the untouched original graph subrecord and a separate complete per-module assembly report. Each module retains exact source/import/export/Core/position bytes, producer observations, pre-entry request, post-entry observation and complete guarded output/scratch backings. The seven shared assembly originals retain producer-before/after, representation manifest, call report, facts, budgets and derived workspace. Every named file enters the same complete original inventory and fixed 1 MiB chunk protocol. No summary counter substitutes for a missing original.

The single operation's 64 MiB aggregate includes all logical files, duplicate captures and full native backings. Each assembly frontend retains the original 8 MiB output allocation and `65536 + 128 * (source_bytes + 1)` scratch allocation, plus both regions' guards. The code checks the necessary complete-backing lower bound before mapping and the actual complete retained total before writing artifact chunks. A syntactically valid envelope can still be refused at the actual capture gate. The 64-module syntax upper bound is not a promise that 64 modules fit. The shared context remains 600 seconds; each native child remains 20 seconds plus the original 3-second cleanup bound.

A source artifact and a derived workspace have distinct roles and immutable metadata. Even if two envelopes or the old Core workspace yield byte-identical canonical Core, their candidate references retain their distinct source bindings. The artifact namespace keys include kind and metadata as well as content SHA; shared Core bytes do not authorize exchanging original source refs, hashes or derivation receipts. Replay, verification and emission re-read the same retained relation; they do not rerun or silently substitute the assembly representation stage.

The source controls exercise this framing, exact binding, complete retained-byte review and negative cases with model producer results. Only the updated independent installed Word64 qualifier can establish the real MCP/native route, including original request replay and restart. Its actual source pair, owner terminals, per-call records, untouched limits and report remain the acceptance evidence.
