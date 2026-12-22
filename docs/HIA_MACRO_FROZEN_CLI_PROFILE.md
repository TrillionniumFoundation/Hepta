# Explicit frozen Codex CLI metadata profile

`codex-0.172.0-alpha.2-frozen-v4` is a separate, opt-in launcher admission
profile. It fixes a concrete preparation incompatibility: the observed CLI
still lists `plugin_discovery_prefetch` and `code_mode_host_grpc`, but their
stage is `removed` and their value is `false`. The original v3 preparer
rejects that table. Its default and rejection remain unchanged.

The v4 profile retains **every original argv restriction**, including
`features.plugin_discovery_prefetch=false` and
`features.code_mode_host_grpc=false`. It does not omit an unavailable flag,
enable either feature, infer that a removed feature is usable, or fall back
to another model. The actual read-only configuration observation accepted
those original flags; it did not establish that a provider turn can run.

## What is frozen

| Input or restriction | Admission rule |
| --- | --- |
| CLI version stdout | Exact bytes `codex-cli 0.172.0-alpha.2\n` |
| Complete feature stdout | 14,843 bytes, 226 unique rows, SHA-256 `bfa5ab8737d025d41142e6f7e67428a2d5848d3fafdb2e454441549a3acb483e` |
| Two removed required features | Exactly the two names above, each `removed` and `false` |
| Other required feature names | Present and not removed in that exact table |
| Actual CLI and Code Mode host images | Separate exact byte identities in each new binding, checked before exec |
| Requested model | Explicit, nonempty, bounded selector; no inferred or default model |
| Provider matrix | Original task/arm path shape, low effort and only rounds 1, 2 or 3 |
| Configuration argv | Same ordered flags as v3, including read-only sandbox, no approval, empty MCP/plugin maps, disabled web and the full feature restriction tuple |
| Startup warnings | Only the original exact `skip_host_skill_discovery` warning |
| Provider response | Original structured-output/usage parser; actual tool items remain rejected |

The original feature bytes are retained in
`benchmarks/hia_macro_multistep/provider_profiles/codex_0172_alpha2_features.stdout`.
The profile freezes the **whole** table, including rows that are not in the
restriction tuple. Added, removed, reordered or changed rows and whitespace
drift require an explicit successor profile. A newer version is not silently
accepted even if its CLI name is unchanged.

The preparer embeds complete version and feature stdout in the generated
launcher configuration and saves both originals next to `BINDING.json`.
Runtime admission checks the embedded profile again. The pre-exec receipt
records its compact identity; original-receipt verification reconstructs the
entire argv and checks that identity. CLI, host, response-schema, process
group and source identity checks remain in force. The v2 executable receipt
wire format remains compatible; the v4 configuration makes its added
`registered_frozen_cli_profile` field mandatory.

These are metadata and byte-identity checks. Supplied metadata files are not
authenticated vendor attestations. A binary hash alone does not establish
what a CLI or its resolver will do. Effective tool availability, provider
authorization, model response identity and model weights are not attested by
this profile. The recorded `provider_compatibility_qualified` and
`complete_capability_isolation_attested` fields remain false. The Code Mode
host remains an explicit dependency, as in v3.

## Preparation and execution boundary

The current read-only observation confirms the exact version and complete
feature table on one existing local CLI image, with separate child receipts,
complete stdout/stderr, stable CLI/host hashes and reaped children. It makes
zero model calls. An earlier read-only model-catalog attempt exited before
initialization returned; no selector or model list was obtained. Its cause
was not established, and no provider turn was retried or declared eligible.

The actual model selector and first fully observed provider invocation are
still missing. **Provider qualification and P2 benefit remain HOLD.** The
fixture model name used in unit tests is deliberately not a usable-provider
claim. Tests execute only explicitly authored non-provider programs.

After an actual selector is established, collect and retain the original
read-only `--version` and `features list` stdout from the exact chosen CLI.
Then explicitly select the new profile:

```text
python -B tools/prepare_hia_macro_launcher.py \
  --registration /absolute/private/REGISTRATION.json \
  --feature-list /absolute/observed/features.stdout \
  --cli-version-output /absolute/observed/version.stdout \
  --profile codex-0.172.0-alpha.2-frozen-v4 \
  --real-cli /absolute/existing/codex \
  --model EXPLICIT_QUALIFIED_MODEL \
  --campaign-root /absolute/NEW-CAMPAIGN \
  --output /absolute/NEW-LAUNCHER
```

This command prepares `codex_exec_v4.py`, `BINDING.json`, the unchanged
warning allowlist and the original metadata. It does not invoke the model.
Omitting `--profile` retains v3 behavior. Supplying version metadata to v3,
or selecting v4 without it, is rejected instead of ignored.

The launcher can then be supplied to the existing separately registered
`qualify_hia_macro_prospective.py prepare` entry, using the same explicit
model, exact new launcher binding, warning file, native bridge/build receipt
and independently checked feasibility. The original campaign remains two
calibration tasks plus four heldout tasks across four arms. Each cell retains
180 seconds, 32,768 conservative model tokens and three proposals. This
change does not restart a failed attempt, refund overhead or failures, alter
the native planner or the StrongOrdinary baseline, or change the unknown-cost
and process-settlement freeze rules.

The f8 prospective mechanism capsule remains evidence for its original
source. Changing the provider module and adapter changes source identity, so
its successful zero-model control cannot qualify this successor's real
provider path. The historical 1,020-evaluation NDU result and all original
failures remain retained. Neither this profile nor its tests establish
Agent net benefit.

## Directed controls

`tests.test_hia_macro_frozen_cli_profile` checks exact metadata admission;
version and whole-table drift; both removed-feature false-to-true changes;
removal of every original restriction; dependency/warning drift; absent
model and changed round bound; the unchanged v3 rejection; and refusal to
claim provider compatibility by editing the embedded metadata. A real
authored executable fixture checks same-process exec, exact argv and
receipt reconstruction. Changed CLI or host bytes are rejected before an
exec receipt; the non-provider fixture output is refused by the unchanged
provider parser. All such fixture results remain source controls, not model
or benefit measurements.
