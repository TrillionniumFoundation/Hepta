# Explicit Codex 0.144.1 compatibility for the pre-proposal boundary

This is the opt-in profile
`codex-0.144.1-linux-x86_64-configured-gpt-6.1-sol-xhigh.v1`.
It is a different contract from the historical 49-feature launcher. That
launcher, its provider, its original feature refusal and its five-field usage
parser remain unchanged. A new profile is never selected automatically after
the historical launcher rejects a CLI.

The selected native CLI is Codex 0.144.1 for Linux x86_64. Its observed
SHA-256 is `a96f944d1a596dbfb7fdd84f482be5c50e34b04bb371126840d873e4ebf26902`
(298,520,624 bytes). The co-located Code Mode host is
`107cc233a8d90a545ee9647c527c1161068512880f1ee4eda2415eb7d33a700b`
(46,131,096 bytes). These identify the installed binaries used in the
metadata check; they do not authenticate a publisher or prove reproducible
correspondence between a binary and source.

The official source inspected for semantics is OpenAI Codex tag
`rust-v0.144.1`, commit
[44918ea10c0f99151c6710411b4322c2f5c96bea](https://github.com/openai/codex/tree/44918ea10c0f99151c6710411b4322c2f5c96bea).
The model selector and reasoning effort are the existing configured
`gpt-6.1-sol` and `xhigh`, with the existing OpenAI provider.
Preparation fails if those selected settings or the two binary identities differ.
It never installs a provider, changes a model, reads an auth file, changes an
account, changes network permissions, or modifies the configuration.

## What is established before a proposal

Preparation runs only the actual CLI version and feature metadata commands.
It records their original stdout/stderr and all 92 current feature names/stages.
Unknown, missing, duplicated or differently staged entries refuse admission;
a registered restriction observed enabled also refuses. The resulting
create-only binding contains original feature bytes, byte length, digest,
the exact configuration and both executable identities. The metadata command
does not prove what tools the model will see.

For a real request the launcher requires the exact registered argv, public
task/arm/round directory, model, effort, output schema, state and log paths.
It remains the original owned process group and session leader and calls
exec without creating another owner. The existing bounded Linux transport
retains its waitid/WNOWAIT custody, one signal-before-reap cleanup, original
streams and strict parser. Only an explicitly selected current binding is
accepted; there is no direct-binary or old-binding fallback.

Per-call flags keep approvals at never, sandbox at read-only, web search
disabled, plugins/MCP empty, local task state/logs and the current registered
feature settings. The current CLI supports ignore-user-config for exec;
auth still uses the existing CODEX_HOME. Requirements and rules remain in
effect; ignore-rules and sandbox-bypass flags are forbidden by the closed argv.
Strict configuration rejects unknown keys.

## Every original switch has an explicit relationship

The original list has 49 unique names. Thirty remain registered: 29 are
requested false, and the stable Code Mode host remains an enabled, pinned
dependency as in the retained host-enabled policy. Nineteen no longer have
same-named feature entries. They are not silently called disabled or
equivalent controls.

| Original feature name | Current registry relationship | Explicit current handling |
|---|---|---|
| `apps` | Registered stable | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `apps_early_resource_discovery` | No same-named current registry entry | Send no invented setting. No behavioral equivalence is asserted; unknown/tool events fail the closed stream contract. |
| `plugins` | Registered stable | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `plugin_sharing` | Registered stable | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `remote_plugin` | Registered stable | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `plugin_discovery_prefetch` | No same-named current registry entry | Send no invented setting. No behavioral equivalence is asserted; unknown/tool events fail the closed stream contract. |
| `hooks` | Registered stable | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `shell_tool` | Registered stable | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `shell_snapshot` | Registered stable | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `shell_snapshot_v2` | No same-named current registry entry | Send no invented setting. No behavioral equivalence is asserted; unknown/tool events fail the closed stream contract. |
| `unified_exec` | Registered stable | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `unified_exec_tty` | No feature; the spelling remains an argument/capability field | Disable registered unified_exec and shell_tool. Do not assert that the old TTY flag still exists. |
| `incremental_exec_tools` | No same-named current registry entry | Send no invented setting. No behavioral equivalence is asserted; unknown/tool events fail the closed stream contract. |
| `deferred_executor` | Registered under development | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `browser_use` | Registered stable | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `browser_use_external` | Registered stable | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `browser_use_full_cdp_access` | Registered stable | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `browser_annotation_api` | No same-named current registry entry | Send no invented setting. No behavioral equivalence is asserted; unknown/tool events fail the closed stream contract. |
| `computer_use` | Registered stable | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `in_app_browser` | Registered stable | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `in_app_local_automation` | No same-named current registry entry | Send no invented setting. No behavioral equivalence is asserted; unknown/tool events fail the closed stream contract. |
| `image_generation` | Registered stable | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `view_image` | No same-named feature; current built-in remains | Do not send a fictitious false flag; retain an explicit residual-capability notice and reject every observed tool item. |
| `multi_agent` | Registered stable | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `multi_agent_v2` | Registered under development | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `multi_agent_v2_dynamic_tools` | No same-named current registry entry | Send no invented setting. No behavioral equivalence is asserted; unknown/tool events fail the closed stream contract. |
| `agent_message_board` | No same-named current registry entry | Send no invented setting. No behavioral equivalence is asserted; unknown/tool events fail the closed stream contract. |
| `agent_message_board_mcp` | No same-named current registry entry | Send no invented setting. No behavioral equivalence is asserted; unknown/tool events fail the closed stream contract. |
| `runtime_agent_instances` | No same-named current registry entry | Send no invented setting. No behavioral equivalence is asserted; unknown/tool events fail the closed stream contract. |
| `memories` | Registered experimental | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `external_agent_memory_import` | No same-named current registry entry | Send no invented setting. No behavioral equivalence is asserted; unknown/tool events fail the closed stream contract. |
| `goals` | Registered stable | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `chronicle` | Registered under development | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `skill_mcp_dependency_install` | Registered stable | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `skill_search` | No same-named current registry entry | Send no invented setting. No behavioral equivalence is asserted; unknown/tool events fail the closed stream contract. |
| `tool_suggest` | Registered stable | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `workspace_dependencies` | Registered stable | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `enable_mcp_apps` | Registered under development | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `code_mode` | Registered under development | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `code_mode_only` | Registered under development | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `code_mode_host_grpc` | No same-named current registry entry | Send no invented setting. No behavioral equivalence is asserted; unknown/tool events fail the closed stream contract. |
| `code_mode_tool_search` | No same-named current registry entry | Send no invented setting. No behavioral equivalence is asserted; unknown/tool events fail the closed stream contract. |
| `artifact` | Registered under development | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `request_permissions_tool` | Registered under development | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `executor_capability_discovery` | No same-named current registry entry | Send no invented setting. No behavioral equivalence is asserted; unknown/tool events fail the closed stream contract. |
| `executor_capability_discovery_v2` | No same-named current registry entry | Send no invented setting. No behavioral equivalence is asserted; unknown/tool events fail the closed stream contract. |
| `standalone_web_search` | Registered under development | Request false with the actual current name; retain observation. Tool-item refusal remains mandatory. |
| `code_mode_host` | Registered stable dependency | Keep enabled and pin the actual co-located binary. This is deliberately not complete capability isolation. |
| `skip_host_skill_discovery` | No same-named feature | Use current skills.include_instructions=false and orchestrator skills/MCP suppression. These are different controls; executor discovery is not attested absent. Never clear bundled skills. |

## Current residual capabilities and refusal

[Current tool construction](https://github.com/openai/codex/blob/44918ea10c0f99151c6710411b4322c2f5c96bea/codex-rs/core/src/tools/spec_plan.rs)
adds view_image when an execution environment is available, and apply_patch
can depend on model metadata. Missing old feature names therefore do not
establish a tool-free model. The binding and launch receipt always state that
these residual capabilities may remain and complete capability isolation is
not attested. Any observed tool item, including a future or otherwise unknown
item, invalidates the response and freezes later proposals.

This is an observation barrier. A tool's started event can follow dispatch;
rejecting that event does not prove that no prior effect occurred. The
read-only sandbox and retained user/system policies are the actual execution
controls. This profile does not claim stronger isolation than those controls.

Current instruction suppression uses skills.include_instructions=false and
orchestrator.skills.enabled=false/orchestrator.mcp.enabled=false. It is not
a claim that host or executor discovery is absent. In particular, this
profile never requests skills.bundled.enabled=false, which current
[skills service code](https://github.com/openai/codex/blob/44918ea10c0f99151c6710411b4322c2f5c96bea/codex-rs/core-skills/src/service.rs)
can implement by clearing an existing bundled skills directory.

## Usage, owner and stopping boundaries

[Current JSONL usage](https://github.com/openai/codex/blob/44918ea10c0f99151c6710411b4322c2f5c96bea/codex-rs/exec/src/exec_events.rs)
has four fields: input_tokens, cached_input_tokens, output_tokens and
reasoning_output_tokens. Every field must be a nonnegative signed-64-bit
integer, cached input cannot exceed input, and this bounded nonempty proposal
requires nonzero input and output. Absent, added, malformed, repeated or
ambiguous zero usage leaves charged tokens unknown and freezes later calls.

The original conservative token-budget convention remains reported input +
reported output + reported reasoning. Cached input is retained, not added.
The CLI does not report cache_write_input_tokens in this version; its value
is null/not-reported, never a synthetic zero. The
[current event processor](https://github.com/openai/codex/blob/44918ea10c0f99151c6710411b4322c2f5c96bea/codex-rs/exec/src/event_processor_with_jsonl_output.rs)
can substitute default zero usage if no token event arrived, which is why
that completion cannot qualify. Some detail fields may also be defaults
inside the CLI; the receipt preserves CLI reports and does not attest the
completeness of underlying provider counters.

The HTTP request count, invoice/tariff, billed monetary cost and overlap
between reasoning and output remain unknown. A monetary-cost comparison or
claim of complete provider accounting is BLOCKED. This profile permits only
the separately labeled reported-token budget. It never reports unknown
billing as free work or zero cost.

The original outer allowance remains 180 seconds, 32,768 reported charged
tokens and at most three scheduled proposal rounds. Known costs of failed
attempts are retained. Unknown usage, tool/protocol violations, an overrun,
changed identities, missing original receipts, uncertain cleanup or an
unsettled owner freeze later attempts. A content rejection can be shown only
in a later already-budgeted round after all original process/usage conditions
settle. There is no retry, parsing repair, alternate account/model or
replacement owner. Restarting at an existing attempt directory refuses.

The pre-proposal selector remains advisory and precedes the one real proposal.
It cannot invoke adoption or waive the original verifier, proof, loader,
ownership or catalog contract. Actual model execution needs original
process/stream evidence; source fixtures and metadata preparation are not
model observations. A comparative NDU benefit still requires actual matched
tasks, original budgets, all failed/unexecuted action costs and independent
ordinary-control evidence.

## Scope of validation

The committed feature fixture is the original 5,688-byte metadata output,
SHA-256 a5bb16b60fb62e271f13544c9caa05eae4e658e85ae6476e2ddd1cc49bd01463.
It contains no model response. Protocol controls use explicitly authored
streams to exercise unknown usage, tool events, owner/session mismatch,
budget overrun, restart replay and source/config drift. Passing those
controls does not establish model quality, model tool absence, native NDU
performance or economic benefit. Real metadata preparation reports
PREPARED_METADATA_ONLY and model_calls=0.

The pre-proposal CLI requires the additional explicit selector
`--provider-profile codex-0.144.1` for a current binding. Its default remains
`legacy-v3`; a current binding cannot trigger an automatic fallback from that
selector. The public `6afe64848794e26f322e037808f1fc0b07e485b2` pre-proposal
adoption-schema, u64 and observation-flag controls remain in force.

The current provider identity also records the exact current adapter, provider,
preparation and pre-proposal sources plus the reused transport, parser, request
helpers and transport-limits document. It checks the same bytes before dispatch
and after the original attempt. Source drift freezes later attempts and keeps
spent known costs; this consistency check is not publisher authentication.

## Metadata preparation and the first campaign

The metadata output and future campaign are separate physical directories. Both
must initially be absent, absolute and canonical, with existing parents and no
Git ancestor. Neither may contain the other. Symlinked parent aliases and
pre-existing roots are rejected before CLI metadata commands.

Use `prepare_hia_macro_codex0144.py --output <new-metadata> --campaign-root
<new-campaign>` with the existing explicit CLI/model/effort/task arguments.
Preparation writes the single-link launcher and binding beneath the metadata
root and leaves the future campaign absent. The original
`hia_macro_preproposal.py ordinary --output <new-campaign>` entry then creates
that campaign through the unchanged new-only `Evidence` owner, using
`--launcher-binding <new-metadata>/binding.json` and the launcher path from that
binding. Its existing matrix check binds the evidence root to the separately
declared campaign. The metadata root is never removed or repurposed.

Repeating preparation against an existing metadata or campaign root is refused.
Repeating the original preproposal output is also refused by `Evidence`; there
is no resume, replacement owner or automatic model retry. A successful
metadata-plus-stop control is zero-model evidence only. It cannot establish
provider authentication, model usage, a successful proposal or NDU benefit.
