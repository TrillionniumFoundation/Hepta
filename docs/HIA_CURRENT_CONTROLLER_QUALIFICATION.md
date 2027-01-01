# Explicit current-source controller qualification

## V4 R2 interface controls

The current interface adds exact long-option parsing and a separate failure event to the reviewed V3 controller. Abbreviations and repeated options are refused, including split and equals spellings and aliases that share a destination. Required arguments, explicit private-operation authorization, admission checks, original commands and native budgets retain their existing meaning. Ordinary help remains an argparse exit.

On a new complete independent copy of commit `83f8b04d36a14875a027b8694a0ee1e03d01a175`, the frozen V4 R2 files passed all **37 controller source methods** through the unchanged `tools/run_hia_unittest_gate.py` entry on Python 3.12.16. The existing current-MCP module separately passed all **24 methods**. Both runs had zero failures, errors and skips. The abbreviation control first ran against V3 production: one test method reported ten expected subtest failures, because abbreviated options reached the product-preflight fixture. No HIA VM or native call was made by these fixture tests.

The nine new methods exercise real argument parsing, repeated parses, split/equals duplicates, same-destination aliases, missing authorization, help, original exception propagation, broken stderr, a live harmless Python child, actual missing-source subprocess errors and preservation of an existing evidence directory. The remaining 28 controller methods retain their previous scope. These 37 methods are a new-version result; they do not turn V3's historical 28-method observation into a native qualification.

For a non-`SystemExit` exception raised inside the entry function, the wrapper attempts one stderr record with the fixed marker `HIA_CURRENT_CONTROLLER_ERROR ` followed by canonical JSON with schema `hepta.audit.current-controller-cli-failure.v1`. The record states that qualification did not pass, execution may have occurred and cleanup is unestablished. The original exception and traceback are retained. This is one marked event within stderr; **the entire stderr stream is not a JSON document**.

The wrapper does not terminate or reap an active child on interruption, add a phase deadline, retry a call, overwrite a previous output or broaden execution authority. Import failures before the wrapper, argparse exits, hard termination and broken stderr need not produce the event. The live-child test performs its own bounded cleanup after observing this boundary; that test cleanup is not a product guarantee.

The V4 independent source review approved running exact-source gates. Complete-checkout contract and Core-only results are recorded separately in [the V4 source integration record](audit/HIA_CURRENT_CONTROLLER_SOURCE_CONTROLS_V4_R2.json). Current controller construction, private installation, discovery, production activation and complete Worker lifecycle remain separate, unexecuted qualifications for this candidate.

## Historical V3 source observation

The frozen V3 candidate passed 28 source-control test methods on Python 3.12.16 with zero failures, errors and skips. The same 28 methods passed through the original `tools/run_hia_unittest_gate.py` entry; these are not 56 independent methods. A new object-directory drift control first failed against V2, then passed against V3. V1's 25 methods and V2's 27 methods remain separate observations.

The tests used a minimal private source copy, exact custody/test-entry dependencies, real temporary Git repositories, file/inode changes and harmless Python fixture processes. Native admission and installer boundaries are explicit fixtures. **New HIA native executions: 0; new HIA VM executions: 0. Current controller construction, installation and discovery have not run.**

The [V3 source-control record](audit/HIA_CURRENT_CONTROLLER_SOURCE_CONTROLS_V3.json) was frozen before independent review and correctly retains its pending-review status. A later independent read-only review approved controlled exact-source qualification, with no mandatory code changes. That review is not an execution result. Its exact record is 8,327 bytes, SHA256 `a266c6674f2ec3edc44f5d8ed1ff149ff46aa29a26a7245f65f69c0fd85952dd`. Complete-repository integration checks and native qualification remain pending. All native counts below are requirements for a future complete run, not newly observed passes.

## Product and qualifier identities

New entries: [current_controller.py](../experiments/hia_controller_components/current_controller.py), [qualify_current.py](../experiments/hia_schema_controller/qualify_current.py), [assemble_current.py](../experiments/hia_controller_components/assemble_current.py). Historical `assemble.py` and `qualify.py` retain their fixed f943 source/artifact pins. New entries invoke the original source-bound admission, component, packer, fixture and installer implementations without fallback.

- **Product:** the complete clean checkout selected by `--root`, `--expected-head`, `--expected-tree`. The [current-source contract](../experiments/hia_mcp_native_rebuild/current_contract.py) binds raw Git objects, tracked bytes/modes, physical identities and repository metadata. Partial/promisor repositories, alternates and replacements are refused.
- **Qualifier:** actual entry/helper/contract files are captured before product preflight. Assembly also captures the schema qualifier before import. Their identities and the Python executable/version are distinct from product HEAD/tree and are rechecked.

The audit's frozen product reference is `9a26894ff9da20a9da97e616205b28c9f58c65ad`, tree `fd95168f8d9979f8351ce9b220301357ecd8e237`. The unchanged custody dependency was published with `83f8b04d36a14875a027b8694a0ee1e03d01a175`. These references do not establish controller qualification. Every invocation still supplies the actual full identities. Archived or relocated files cannot silently replace original physical evidence.

## Three stages

| Stage | Required inputs | Original work and final success report |
| --- | --- | --- |
| 1. Components | Complete product identity; fresh private output | Original stdio/stateful/install-tools commands; `components.json`, status `CURRENT_SOURCE_CONTROLLER_COMPONENTS_BUILT_PRIVATE` |
| 2. Schemas | Same product identity; four original predecessor directories/hashes; three paired consumer/bridge directories and six hashes | Original CurrentG3/bridge admission, packer, fixtures and executable cases; `schemas.json`, status `CURRENT_SOURCE_THREE_SCHEMA_CONTROLLERS_QUALIFIED` |
| 3. Assembly | Same source/interpreter/qualifier identities; original successful component/schema reports and hashes | Fresh schema readmission, exact staging domain, original installer and 36 refusals; `controller.json`, status `CURRENT_SOURCE_PRIVATE_CONTROLLER_INSTALL_PASS` |

Stages 1 and 2 supply separate inputs to stage 3. Stage 3 reopens original evidence and independently admits actual schema bytes again. Hashes and status strings do not replace the original checks.

### 1. Components

| Original command | Output option | Required scope |
| --- | --- | --- |
| `tools/qualify_hia_controller_stdio.py` | `--directory` | 26 original stdio methods and complete products |
| `tools/qualify_hia_controller_stateful.py` | `--output` | 58 original prepare/receipt/supervisor methods and complete component construction |
| `tools/build_hia_controller_install_tools.py` | `--output` | All three install tools and original compilation records |

This is the original B0/Python/GNU ld to B1/B2 route, not a replacement for complete B3 cold qualification. Actual source inputs, images, receipts and B1/B2 equality are checked. Complete behavior of job-entry, job-submit, job-observation, job-cancel and job-launch remains explicitly pending beyond component construction.

### 2. Three schemas

The four predecessor options are `--baseline`, `--generations`, `--object`, `--slot-packer`, each with a matching `-report-sha256`. Baseline/generations point to original `chain.json`; object/slot-packer to original `report.json`. All four are distinct original directories outside product source.

| Profile | Source under `examples/hia_bootstrap/` | Qualified member |
| --- | --- | --- |
| input | `agent_schema.hepta` | `hia-agent-mcp-input-schema` |
| response | `agent_response_schema.hepta` | `hia-agent-mcp-response-schema` |
| verify | `agent_verify_response_schema.hepta` | `hia-agent-mcp-proof-schema` |

Each profile requires its consumer directory/hash of `report.json` and bridge directory/hash of `bridge.json`. The bridge is the original sibling `<consumer-name>-bridge`; actual `input.hepta` must equal the complete source. V3 additionally binds the consumer report's actual `object_folder` to the explicit object predecessor.

Optional `build-missing` builds input and verify through the original four-part builder: complete success requires 20 consumer plus 50 bridge calls and original admission. Its `missing-schemas.json` status is `CURRENT_SOURCE_TWO_SCHEMA_BRIDGES_COMPILED_UNEXECUTED`; generated schema targets have not yet been qualified by execution. The response pair remains separately required.

`qualify` retains original build/pack/fixture/exercise/source-test implementations. Complete success requires 15 packing calls, 25 original schema source methods, 282 controller calls and 270 native-adapter calls in their respective recorded domains. Do not add these as independent Worker invocations. The fixture records its actual service-record count and 12 tool kinds; the historical literal 42 remains separate. These 25 future schema methods are distinct from the 28 candidate source methods already executed.

### 3. 23 staging inputs, 19 package members, 20 installed files

| Staging group | Count | Members |
| --- | ---: | --- |
| Stdio | 7 | request, reply, terminal, negotiation, catalog wire, resource URI, job terminal receipt |
| Stateful | 8 | worker prepare; job receipt, supervisor, entry, observation, cancel, launch, submit |
| Schemas | 3 | input, response, proof |
| Catalog | 1 | Exact-source `HIA_AGENT_NATIVE_TOOL_CATALOG.json` |
| Installer | 1 | `hia-controller-install` |
| Tools | 3 | `hia-subprocess`, `hia-directory-package-build`, `hia-release` |
| **Total** | **23** | **19 package members plus installer and three tools** |

The package has 18 executable members and one catalog JSON. Installation adds `hia-controller.json`, yielding 20 files. The installer/tools are staging inputs. Staging uses 0400 for catalog and 0500 for executable inputs; this is not a separate proof of every installed file's output mode.

The positive installer must return the actual 96-byte `HIACTO01` receipt with protocol 26, count 20, package identity and manifest digest. Every installed member is compared with staged bytes; the original 87 execution-trace records and empty scratch are reconciled. The narrow installer trace does not describe tool use during component generation.

All 36 refusals remain mandatory: 15 named request/seal/pin/deadline/publication controls, 19 per-member oversize cases, missing-role and symlink-role. First 34 require exit 65; last two exit 74. Every case requires empty stdout/stderr and zero published entries; bound-wrong-protocol also retains actual native-child trace.

## Command templates

These are usage templates, not completed executions. Set every shell variable from verified evidence. Paths are canonical absolute paths; hashes are full hashes of actual original reports. `python_path` is the selected interpreter, `qualifier_root` the frozen qualifier tree, and `product_root`/`product_head`/`product_tree` the complete admitted product. Each output is a new private directory outside source, qualifiers and retained evidence.

The profile requires Linux x86_64, Python `-I -B` without optimization, no ambient `HEPTA_`/`HIA_` selectors, and an executable output filesystem. A noexec evidence drive cannot host these executable outputs. The CLI uses umask 077. Operator flags authorize private qualification; they do not activate a production service.

Stage 1:

```sh
"$python_path" -I -B \
  "$qualifier_root/experiments/hia_controller_components/assemble_current.py" components \
  --root "$product_root" --expected-head "$product_head" --expected-tree "$product_tree" \
  --output "$components_output" --allow-private-local-controller-install
```

Optional construction inside stage 2:

```sh
"$python_path" -I -B \
  "$qualifier_root/experiments/hia_schema_controller/qualify_current.py" build-missing \
  --root "$product_root" --expected-head "$product_head" --expected-tree "$product_tree" \
  --baseline "$baseline_dir" --baseline-report-sha256 "$baseline_sha" \
  --generations "$generations_dir" --generations-report-sha256 "$generations_sha" \
  --object "$object_dir" --object-report-sha256 "$object_sha" \
  --slot-packer "$slot_dir" --slot-packer-report-sha256 "$slot_sha" \
  --output "$missing_output" --allow-private-local-controller-qualification
```

Use the returned original input/verify pair paths and report hashes for qualification. `build-missing` takes no schema pair arguments.

Stage 2 qualification:

```sh
"$python_path" -I -B \
  "$qualifier_root/experiments/hia_schema_controller/qualify_current.py" qualify \
  --root "$product_root" --expected-head "$product_head" --expected-tree "$product_tree" \
  --baseline "$baseline_dir" --baseline-report-sha256 "$baseline_sha" \
  --generations "$generations_dir" --generations-report-sha256 "$generations_sha" \
  --object "$object_dir" --object-report-sha256 "$object_sha" \
  --slot-packer "$slot_dir" --slot-packer-report-sha256 "$slot_sha" \
  --input-consumer "$input_consumer" --input-consumer-report-sha256 "$input_consumer_sha" \
  --input-bridge "$input_bridge" --input-bridge-report-sha256 "$input_bridge_sha" \
  --response-consumer "$response_consumer" --response-consumer-report-sha256 "$response_consumer_sha" \
  --response-bridge "$response_bridge" --response-bridge-report-sha256 "$response_bridge_sha" \
  --verify-consumer "$verify_consumer" --verify-consumer-report-sha256 "$verify_consumer_sha" \
  --verify-bridge "$verify_bridge" --verify-bridge-report-sha256 "$verify_bridge_sha" \
  --output "$schemas_output" --allow-private-local-controller-qualification
```

Stage 3, using actual final report hashes:

```sh
"$python_path" -I -B \
  "$qualifier_root/experiments/hia_controller_components/assemble_current.py" assemble \
  --root "$product_root" --expected-head "$product_head" --expected-tree "$product_tree" \
  --components "$components_output/components.json" --components-sha256 "$components_sha" \
  --schemas "$schemas_output/schemas.json" --schemas-sha256 "$schemas_sha" \
  --output "$assembly_output" --allow-private-local-controller-install
```

## Budgets and host dependencies

| Operation | Original limit or mechanism retained |
| --- | --- |
| Current-G3 consumer/bridge owner | 20 s wall, 10 s CPU, 3 s cleanup |
| Full62 package reference | 120 s wall, 10 s CPU, 3 s cleanup; separate profile |
| Default component compiler invocation | Original `subprocess.run(timeout=20)`; this wrapper does not assert a separately proved cleanup period |
| Stdio transport case | Original 3 s subprocess timeout |
| Schema exercise parent | 20 s, followed by original 3 s cleanup path |
| Schema case child | CPU 10 s, address space 256 MiB, stack 8 MiB; each controller transport timeout 3 s |
| Positive installer | 90 s request deadline, 120 s subprocess timeout |
| Installer refusal case | 30 s request deadline, 40 s subprocess timeout |
| Later discovery, outside these entries | Original seven rounds, 55 s per round |

The outer command wrapper waits for and records original commands. It does not add a whole-phase deadline, a uniform owner or an independent ECHILD/subtree-cleanup proof. Cleanup assertions require the corresponding actual evidence.

Python remains a trusted verifier, driver and bootstrap dependency. Component B0 uses Python compilation and GNU `ld`. Current MCP/template and schema-packer generation also retain host-side Python layout and GNU utilities such as `as`, `objcopy`, `nm` and `objdump` through existing generators. Installation qualification uses the existing Linux `strace` path, sealed memfd and descriptor-based execution. HIA packer output does not retire these generation, oracle or supervision dependencies.

A real run's outer evidence should retain resolved tool paths and binary/dependency identities, interpreter, argv, environment, temporary location and before/after observations. The candidate's Python executable binding does not claim to have measured every shared library or GNU binary. Original component commands receive recorded `PATH=os.defpath`, `LC_ALL=C`, private `TMPDIR` and `PYTHONDONTWRITEBYTECODE=1`; admission rechecks that environment.

## Result interpretation and integration

A complete private assembly report still records `default_changed=false`, `production_activated=false`, `runtime_mcp_qualified=false` and `whole_Worker_lifecycle_qualified=false`. Ordinary borrowed-f0 refusal, execute/adopt permissions and installed service selection are unchanged. This entry does not register or refresh the client's MCP tools.

Discovery remains separate, using the actual private controller and independently readmitted product; see [current MCP readmission](HIA_CURRENT_MCP_READMISSION.md). Full62, controller and discovery results retain separate identities. No one stage inherits another's success.

Preserve outer process status, command intents, original stdout/stderr and complete evidence. The driver attempts to write `FAILURE.json`, but early preflight or persistence errors may leave only an outer result and partial files. Missing final output does not prove no invocation occurred. Keep `execution_may_have_occurred` and `NOT_ESTABLISHED_BY_THIS_RECORD` where execution or cleanup is unresolved. Do not replay an unknown invocation under a new identity.

Before integration, run the original support generator and its check, source gates and repository contract checks on a complete independent checkout. Adding the workflow source gate requires regeneration of `docs/HIA_SELFHOST_CORE_SUPPORT.json`, because the workflow is in the existing support closure. A selected profile or manually edited digest is not generator evidence. Complete-repository checks and all original native controller stages remain pending for V3 in this observation.
