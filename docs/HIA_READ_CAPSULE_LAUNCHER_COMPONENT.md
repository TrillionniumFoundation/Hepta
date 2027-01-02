# Native retained-read capsule and launcher component

This component restores the HIA authentication source and the fixed Linux
x86-64 launcher for the nineteen-role retained-read capability format. Its
builder and qualifier require a completed cold replay of the complete current
source contract and the exact B3 image produced by that replay.

The restored transport source is
`examples/hia_bootstrap/agent_read_launcher_packer.hepta`. Its 6,192 platform
bytes are bound to SHA-256
`3f0463c32d607c007e3367662f0f813df604bf95ae5dd3aadf1dfa90edf3f8b2`,
the original retained-read transport from source commit
`c70309069c56a222cd08d1cea93c6a50d159deb7`. The native packer appends the freshly
compiled authentication image to that exact transport and canonical static ELF
envelope. Host build checks cannot replace either native image or the native
packing operation.

## Contract and qualification

`tools/generate_hia_read_capsule.py` authors the authentication body using the
current SHA-256 source. Its private ABI checks the administrator-selected digest,
the complete manifest envelope and nineteen role positions, dossier extents,
role size and ELF64 x86-64 envelope. The digest in the read-only section of the
output ABI is compared with the computed full-input digest. A JSON request or a
filesystem path cannot select the expected digest through this interface.

`tools/build_hia_read_capsule_launcher.py` first admits the original cold report
and its complete source map. It compiles the authentication and packer with the
admitted compiler, executes that native packer, validates the exact transport,
ELF and authority bytes, rechecks inputs, and publishes new files with fsync.
Every native invocation retains its request, stdout, stderr, output and receipt.

Run `tools/qualify_hia_read_capsule_launcher.py` with Python `-I -S -B`, a fresh
absolute output directory, `--compiler` pointing to the third generation's
actual `produced_image`, and `--cold-report` pointing to the original matching
`cold.json`. Read and verify that image path and SHA-256 from the original nested
qualification report; do not assume an older B3 filename.

The component gate runs nine controls against those exact compiled images. They
cover current authoring/source agreement, cold refusal before output, manifest
authentication and role positions, digest and envelope corruption, operation
and memory bounds, native packer refusals, transport binding, and actual
execution of the resulting launcher without capabilities. This last case must
return a controlled failure, emit no stdout and create no files.


Run the complete qualifier under the repository's existing whole-process owner.
The original compile children retain their 20-second bounds, and the launcher
refusal child retains its 5-second bound. Direct authentication and packer calls
execute in the qualifier process; the component receipt does not by itself
prove an overall deadline or whole-process-tree cleanup.

## Scope still required for a complete Worker

The protocol records used by component controls are authentication inputs;
their role payloads are never executed. They are not installed Worker roles or
a release collection. This component does not build the nineteen role payloads,
the evaluate-full capsule, a current twelve-tool Worker, an install-v1 receipt,
a release subject or an independent release ledger. Its build and qualification
reports preserve explicit false values for those broader completion claims.
The existing entry component, complete role builders, current catalog binding,
full launcher, installer, verifier and independent lifecycle ledgers must still
be admitted together before the native Worker release gate can close.
