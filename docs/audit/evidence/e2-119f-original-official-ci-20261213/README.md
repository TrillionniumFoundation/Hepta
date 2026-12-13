# Original official job logs: Hepta e2 and Runtime 119f

This directory retains four complete decoded original GitHub job logs and a new read-only audit summary. It does not re-run any job.

- Hepta source and native jobs belong to run 49107468988. Both actually checked out prospective merge 13a67a84133dd9f561f369511599ec3d7252f114; its tree 01d3d160be48cfd33d1d0331763248e1593c5621 exactly equals e2cd33240dcf50f92512ccdb38bd4916fcf92706. The source main suite reports 607 tests, OK. The native job completed all declared steps.
- Hepta formal job belongs to run 49107468836 and directly checked out e2cd33240dcf50f92512ccdb38bd4916fcf92706. Its source and machine/object proof gates passed within their declared scopes.
- Runtime audited job belongs to run 49111542185, attempt 1, exact Runtime 119f8f8ee173f1142f689e028a717f79f25ab121 and Hepta 7e9761f656f1ebb271f60927faa6514afbc70fcd. Its final result is HOLD/exit 1. All 79 completed checks were true; this does not override the failed whole run. The first six-owner Core/macOS unsupported-proof case received E_HIA_BUDGET/context after the original 60000 ms context expired, instead of the required E_HIA_HOSTED_SCALAR_PROFILE/verification. The independent leaf context has a different 120000 ms budget. Neither is increased.

ROOT_READBACK.json gives full UTF-8 byte counts, SHA256, Git blob identities, original job IDs and the observed boundaries. The 882943906-byte Hepta native artifact, 4975274-byte formal artifact and 91910561-byte Runtime failure artifact are separate artifacts, not included in these log files. No target-device qualification or whole-system correctness is inferred from a job name or an artifact's existence.
