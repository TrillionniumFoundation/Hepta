# Native installed Worker entry component

The restored component builds a Linux x86-64 native entry that admits the
existing MCP Worker argument vector, binds the installation profile and hands
execution to a separately supplied native launcher. It does not supply that
launcher or the complete Worker capsule.

The policy, packer and syscall adapter originate in Hepta
c70309069c56a222cd08d1cea93c6a50d159deb7. Their author and builder are connected
to the current source tree. Word helpers remain the closed current `ENTRY_HELPERS` sequence in the
entry author, preserving the existing low-to-high read and write order.
Adapter verification uses
tools/hia_native_adapter_binding.py. The dedicated entry packer emits the
ELF header, three calls to the same policy image and the payload in HIA. It does
not widen the separate controller packer's one-call contract.

## Source and build boundary

The entry source, packer source, adapter, author, builder, qualification command
and tests belong to the complete Selfhost-Core source manifest. Building the
entry requires a fresh cold qualification matching that manifest and its
compiler bytes. The builder retains the native compilation and packing
receipts, checks the complete source map again before publication, and syncs
the entry and its parent directory.

The actual component gate is:

    python3 -I -S -B tools/replay_hia_selfhost_cold.py \
      --output /private/entry-cold.json
    python3 -I -S -B tools/qualify_hia_installed_worker_entry.py \
      --compiler /private/entry-cold.cold/qualification.evidence/B3.image.bin \
      --cold-report /private/entry-cold.json \
      --output /private/entry-component

The compiler path is the third generation's produced_image in the nested
qualification report named by entry-cold.json. Verify that nested report's
recorded SHA-256 before using the path; historical cold runners used different
artifact names.

NATIVE_WORKER_ENTRY_COMPONENT_PASS requires the real matching cold compiler,
real compiled admission and packer images, three exact adapter relocations,
eight controls, and unchanged source and input bytes. Native controls cover
the discovery/request argument vectors, changed installation pins, unsafe
state-root spellings, the inherited entry descriptor selector and metadata,
packer extents, complete payload bytes and output canaries. Protocol fixtures
exercise only these byte interfaces. They are never executed or published as
a Worker installation.

The report always retains full_worker_installed=false,
native_worker_install_receipt_produced=false and
selected_release_lifecycle_qualified=false.


The component qualifier must run under the repository's existing whole-process
owner. Its native compile children retain their original 20-second bounds; direct
policy calls execute in the qualifier process. A component report alone does not
establish whole-process-tree cleanup or an overall execution deadline.

## Dependencies still required for an installed release

A caller of tools/build_hia_installed_worker_entry.py must supply the real
Worker profile, complete capsule, exact cold-built launcher, installation
identities and artifact roots. Source restoration of this entry alone cannot
produce those inputs or a hepta.hia.native-worker-install.v1 receipt.

The remaining full producer must restore or replace the read-only and complete
Worker capsule builders, current catalog dispatch, the native install owner
and CLI, and the complete release collection. It must then publish an exact
ordinary inventory and the actual installer receipt before the Runtime
selected-release gate can initialize independent ledgers and dispatch a
Worker. Component images, historical receipts and a Python-hosted Worker do
not satisfy that input contract.
