# Explicit requested/effective feature preflight (v5)

This is a separate, opt-in launcher preparation path. It compares the complete
registered feature inventory with what the same CLI reports after receiving the
unchanged launch restrictions. An unsupported flag, incomplete process,
unavailable required feature, different reported state, or unknown inventory
entry refuses preparation. Refusal retains original evidence and creates no
launcher or binding.

The frozen v3/v4 profiles and their historical results remain separate. A v4
metadata admission is not retrospectively labelled an effective-feature check.
The old v3 rule rejecting required `removed` features is unchanged. Selecting
the exact v4 baseline retains its complete 226-row inventory, exact CLI version,
and both removed feature names with their original requested `false` settings.

## Preparation and consumer connection

Use `tools/prepare_hia_macro_effective_launcher.py` with an explicit CLI path,
model selector, existing campaign registration, registered version output and
complete registered default feature output. The model argument is required but
is not invoked by this tool. A new output directory is required.

```sh
python3 tools/prepare_hia_macro_effective_launcher.py \
  --registration /absolute/REGISTRATION.json \
  --feature-list /absolute/registered-features.stdout \
  --cli-version-output /absolute/registered-version.stdout \
  --real-cli /absolute/codex \
  --model EXPLICIT_AUTHORIZED_SELECTOR \
  --campaign-root /absolute/campaign \
  --output /absolute/new-effective-launcher
```

To retain the independently frozen 0.172 metadata baseline, additionally select
`--baseline-profile codex-0.172.0-alpha.2-frozen-v4`. This does not relax any v4
restriction or establish compatibility for another CLI version.

Preparation runs three ordinary metadata commands in order, using the existing
owned-process transport: `--version`, a default `features list`, and a
`features list` with the exact complete restrictions used by the launcher. Both
feature commands include `--ignore-user-config --color never`. Each command has
a fixed 12-second wall allowance and 65,536-byte limits for each output stream.
Its original argv, return code, deadlines, cleanup status, streams and hashes
are retained. An unsuccessful or incomplete command stops the sequence; no
retry or alternate flags are used. No credential file is opened by the
preparer, and no HOME, CODEX_HOME, persistent configuration, permissions or host
policy is changed.

`PREFLIGHT.json` records success or refusal and preparation wall time. Original
processes and streams remain in `metadata-version/`, `metadata-default/` and
`metadata-effective/` when those commands were attempted. `OBSERVATION.json`
contains the complete comparable observations when available. Only successful
metadata admission creates `codex_exec_v5.py` and `BINDING.json`.

The generated standalone adapter uses schema
`hepta.hia.explicit-codex-launch-config.v5`. It rederives the admission from the
embedded original metadata and process receipts before `exec`, retains every
original restriction and the three-round bound, and freshly checks the CLI,
Code Mode host and response-schema byte identities. `StructuredProvider` admits
this explicit schema, and `validate_launch` requires its matching preflight
receipt in the original launch record. Missing or altered admission cannot be
substituted with a claimed PASS field. The same original PID/PGID, request
schema, model selector, registered campaign paths, output parsing and provider
wall/token accounting continue to apply.

## What is checked

Every table row must be present, bounded and unambiguous. Duplicate/malformed
rows are errors. The assessment distinguishes:

* required feature names absent from either table;
* registered names missing from the effective table;
* unknown effective names outside the registered inventory;
* feature-stage changes or unavailable required names;
* states differing from a requested restriction or enabled dependency;
* changes to registered, otherwise unrequested feature states.

Absent entries are never filled with `false`. Required disabled features remain
disabled in the requested argv even when a CLI no longer implements their
names. `code_mode_host=true` and `skip_host_skill_discovery=true` remain the
explicit original dependencies/settings. No acceptance is inferred merely
from command exit code 0.

## Retained 0.159.2 observation

The two `codex_0159_2_*_features.stdout` fixtures retain the exact original
152-row default/effective metadata. Their SHA-256 values are recorded in
`codex_0159_2_refused_metadata.json`. The observed requested-flags command
returned 0, but `unified_exec` was reported `true` despite its requested `false`,
and ten required names were absent. The new assessment therefore returns
`REFUSED`.

That historical command included all registered `-c` settings but did not
include the launcher's `--ignore-user-config --color never` options. It is not
an exact v5 preflight. No equivalence is fabricated: a CLI that cannot expose
an effective view under the unchanged complete policy remains refused. This
observation establishes a metadata mismatch for that invocation; it does not
establish that a model executed a tool or that capability isolation failed.

## Deliberate qualification boundaries

This gate admits preparation-time reported metadata, not model compatibility,
complete capability isolation, tool-inventory attestation, response-model or
weights identity, credential isolation, billing information, or NDU net
benefit. Metadata is not freshly queried by the standalone adapter for every
model turn. Executable identities and the complete prepared admission are
rechecked then; later external environment or server capability changes are
outside this observation's assurance. A real campaign still needs its own
explicit authorization, frozen provider/model/budgets and original receipts.

Preparation costs and failures are retained separately from campaign costs;
no model tokens are fabricated for metadata commands. Existing launcher and
provider costs inside a campaign remain charged by the unchanged original
transport/ledger. The historical UNKNOWN model-directory request is not
replayed by this tool or these tests.

Tests execute clearly labelled local non-provider programs to verify metadata
process ownership, actual refusal before `exec`, byte drift, exact argv/PID
retention and receipt validation. Replaying historical table bytes through
those fixtures is a functional control, not another real CLI/provider run.
The v3/v4 controls remain part of the validation run. Model calls remain zero.
