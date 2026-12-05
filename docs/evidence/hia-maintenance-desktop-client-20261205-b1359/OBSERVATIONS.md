# Exact desktop client observations

This checkpoint records actual work on the configured Linux x86_64 host `desktop`. It does not freeze or execute the maintenance study and does not qualify a product parent.

## Original operations

| Operation | Original durable job | Actual result |
| --- | --- | --- |
| Fixed CLI locator | 1a243b5037d-e37d-c83c | SUCCESS; existing launcher found at /usr/local/bin/codex; its installation-directory name was not treated as a native version observation. |
| Official 0.159.2 preparation | 1a243be9e49-e37d-c8c1 | FAILED; the 300-second preparation alarm interrupted the version owner after the complete official download and native file verification. Original receipt records QUALIFICATION_INTERRUPTED and complete ECHILD cleanup. |
| Independent version and normal login observation | 1a243c5c0d8-e37d-c948 | SUCCESS in 27.492428154 seconds. Both original 20+3 owners completed; actual version is codex-cli 0.159.2 and normal login kind is chatgpt. Complete native bytes and physical identities remained equal. |
| Configuration-only observation | 1a243cb411b-e37d-c9ce | FAILED; all 19 source controls passed, but the original 90-second owner timed out before any initialize response. Complete cleanup took 1.870853311 seconds, within its original three seconds, with ECHILD, leader reaped and no remaining child. |
| Fixed startup directory and network-environment-name metadata | 1a243ceadb7-e37d-ca1a | SUCCESS; only this attempt's logs/state/cwd metadata and the existence of twelve relevant environment variable names were observed. None of those names was present. |
| Startup logs metadata from a new private copy | 1a243d17afb-e37d-ca5b | SUCCESS; the private logs table had zero rows. Original database and WAL bytes remained unchanged. |
| Startup backfill metadata from a new private copy | 1a243d5231b-e37d-caae | SUCCESS; original state database had 44 thread rows, and backfill singleton status was running with no last-success time. No message or thread identifier was returned. |

The configuration child sent exactly one initialize request and received zero stdout/stderr bytes before the original deadline. It issued no thread/start or turn/start request. All operations in this checkpoint have zero requested model turns and zero maintenance cells.

## Official native identity

Release: OpenAI Codex rust-v0.159.2, upstream commit ff6aec96948b70d94983af2641a6b67c94faeff5.

- Full official wheel: 138688522 bytes, SHA-256 0e33d45dc6f5dcdae3e1d6432fd85a4dfe38b26bd080b6b14c60daad120c4769.
- Complete wheel inventory: ten members, all read through their CRC and SHA-256.
- Exact ELF64 little-endian x86_64 native client: 286754152 bytes, SHA-256 1748767b230ebfc3d4ab7e4e254920d0c0ad9691fd8c11f190e7d44511a4a92e.
- Actual executable: /tmp/hia-maintenance-codex-01592-desktop-20261205-b1359-v1/codex.
- Original process owner: 17601 bytes, SHA-256 36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2.

## Concrete configuration finding

The pinned upstream CLI calls app-server with LoaderOverrides::default. The exec implementation separately honors ignore_user_config. A configuration read through app-server therefore cannot certify an exec process using different configuration-loading semantics.

The new evidence-only helper removes the ineffective ignore-user-config argument. One corresponding command assertion changes from assertIn to assertNotIn. All remaining helper source and test assertions are unchanged, and the resulting nineteen controls actually passed. These files are not wired into the production proposal provider.

The normal user/project configuration and managed requirements must be observed in the same client used for inference. This checkpoint never reached a configuration response, so effective model, provider, retry fields and policy have not yet passed actual observation.

The pinned upstream initialization path calls rollout::state_db::try_init before installing logging or accepting stdio. Its backfill path awaits metadata import. The observed private backfill state is consistent with that startup stage being unfinished; it does not independently prove the exact stack location of the stopped process. No copied credential or changed HOME/CODEX_HOME is involved. The next implementation must account for the shared client-state preparation cost and preserve the study's unchanged per-cell wall/token limits.

## Evidence handling and scope

Source, intent, original start/status/read messages, full filtered output and the original owner receipts are retained. Raw tool JSON remains raw text, so original integers are not rounded through JavaScript parsing and serialization. The published login observation contains only the normal client kind and a hash/length of its output. Raw credentials, client configuration values and client stderr are not published.

The two failed episodes remain failures. No product budget, source tuple, 45-case result, native payload case, maintenance protocol, or original UNKNOWN device operation is changed by this evidence commit. Client-state setup, same-process inference, measured model usage and the real maintenance comparison remain open.
