# Current-source v9 module compiler worker

This explicit development profile installs the complete current v9 compiler
through four HIA owners, the existing 99-byte classic-to-slot bridge and the
HIA Core-JSON CLI packer. The ordinary worker consumes the resulting executable
through `module-built-classic-v9-object-development-v1`.

The frozen `module-built-classic-object-development-v1` profile is unchanged.
The new outer profile does not inherit the historical G3 source lineage. HCC5
module framing and the v5 slot ABI remain transport formats; the source and
installation profile are separate v9 contracts.

## Build and consume

Use a clean exact public checkout and a fresh report path. The original cold
gate retains its 180-second owner and 3-second cleanup bounds:

```sh
python3 -I -B tools/replay_hia_selfhost_cold.py --output /absolute/new/cold.json
python3 -I -B experiments/hia_compiler_modules_v9_worker/build.py \
  --root /absolute/Hepta --expected-head FULL_PUBLIC_COMMIT \
  --cold /absolute/new/cold.json --output /absolute/new/module-build
```

The builder prints the actual `module-manifest.json` path and SHA256. Select
those exact bytes with the ordinary worker's existing administrator arguments:

```sh
python3 -B -E -s -m hepta.hia_agent_worker \
  --selfhost-module-profile module-built-classic-v9-object-development-v1 \
  --selfhost-compiler-manifest /absolute/new/module-build/installation-files/module-manifest.json \
  --selfhost-compiler-sha256 ACTUAL_MANIFEST_SHA256 --installation-manifest
```

The three discovery hashes and request/response wire protocol are unchanged.
The new producer admits explicit primitive v8/v9 Core with scalar exports and
canonical object output. Module selection requires its paired administrator
manifest and pin and is exclusive with other producer, helper, delivery and
execution selections. Tool arguments cannot select it.

## Source and native evidence

The complete compiler has 126 functions, 1520 blocks and 8057 operations. Its
four original bodies are partitioned without renaming or rewriting. The new
module image is 679936 bytes with its callable slot entry at 676568. The former
profile's 676804 entry is not compatible with this image.

Four independently owned stages make 4, 10, 8 and 16 actual native calls.
Every stage retains the original 20-second wall, 10-second CPU, 3-second
cleanup, 256 MiB address-space and 8 MiB stack bounds. After ECHILD, the parent
reconciles original mutable storage identity, full buffers, guards and actual
returned prefixes. Whole-Core admission precedes module compilation. Source
membership, bytes, metadata, current cold input, exact owner roster and every
stage handoff are rechecked before publication. The installer then reads its
own closed manifest through the same selector used by the ordinary worker.

`run_bridge_controls.py` preserves the original five independent machine
observer fixtures and two HIA packer refusals for the actual 99-byte bridge.
`run_worker_qualification.py` sends real ordinary worker requests for all four
v9 word operations, complete encoding re-emission and durable request replay.
It also imports the complete original compiler Core through the existing path
artifact mechanism, preserving all 126 functions, 1520 blocks and 8057
operations. Its native object uses the eight existing implicit scalar exports;
the positive input does not add an export list or remove any function body.
The gate re-emits that complete object and checks fresh worker request replay.
The original Core interface refuses an explicit borrowed `f0` export during
candidate import, before any producer call; this is a separate negative
control. A workload referring to the same compiler's
existing `f66` helper supplies context structure only; no generated object is
invoked and this gate does not claim execution of the compiler entry.
Its observations are local process evidence; Rust MCP/SSH requires its own
separate gate. `run_admission_controls.py` checks actual installation mutations
without mapping or executing any target image.

## Real MCP observation

`run_mcp_qualification.py` observes both complete subjects through the actual
Rust MCP controller and its SSH-owned worker. It retains path-capture bytes,
native object and encoding receipts, original controller replay and fresh
worker replay. It does not invoke either generated object.

The caller must supply all four new object observations from the matching
successful local worker gate:

| Required argument | Actual local artifact |
| --- | --- |
| `--expected-word-object-sha256` | SHA256 of `candidate.o` |
| `--expected-word-object-bytes` | Byte length of `candidate.o` |
| `--expected-complete-object-sha256` | SHA256 of `complete-compiler.o` |
| `--expected-complete-object-bytes` | Byte length of `complete-compiler.o` |

The observer also requires the exact public Runtime and Hepta commits, the
actual Runtime executable, and the new installation manifest and its SHA256.
Historical object sizes, copied PASS reports and local object pins do not
provide MCP qualification.

Choose one explicit environment. `existing-dev-ssh-v1` requires
`--existing-dev-root` and `--existing-dev-ssh-target` for an already working,
same-user loopback SSH connection under the Runtime fixture's existing policy.
It does not alter SSH authentication or service configuration.
`github-disposable-ssh-v1` requires `--allow-disposable-sshd` and the original
actual GitHub-hosted runner environment. The two environment selections have
separate prerequisites and cannot be combined. The original 180-second MCP,
120-second worker and 45-second installation-discovery bounds remain intact.
At this source publication the real MCP gate is pending execution; its own
completed report on the exact new sources is required.

This remains an explicit repository development installation. Host Python
still owns whole-Core admission, partitioning, framing checks, source custody,
process ownership and publication. The module-built compiler is not promoted
to a cold-qualified product by its seed's cold report. This profile provides
no shared delivery, evaluation, adoption, rollback, slot or target execution
authority, no automatic user-module partitioning and no all-input refinement
proof. Its separate positive and negative gates must pass on the precise
published source before merge; this document is not an execution receipt.
