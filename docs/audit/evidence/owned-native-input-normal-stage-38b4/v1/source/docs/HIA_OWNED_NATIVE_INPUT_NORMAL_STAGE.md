# Normal installation-owned native inputs

`tools.hia_native_cold_chain` has an explicit optional
`--installed-input-profile owned-native-inputs-v1` selection. The default
`external` selection retains the existing cold, post-bootstrap, release,
installation, verification and installed-source-rebuild behavior.

The selected stage starts **after** that complete existing chain has written
its original `qualification.json`. It is incompatible with `--stop-after-cold`
and requires the ordinary HIASET01 collection domain. The new stage never sets
the original chain's pass flags in advance, rewrites its final receipt, or
reinterprets an earlier failed chain as a successful one. An added-stage failure
produces a separate failure and leaves the completed original receipt intact.

## Actual normal consumers

The stage reads and externally binds the original chain and construction
receipts, the complete native source map and every declared source file, the
actual B3/cold pair, the constructed source exporter, and the complete ordinary
collection. `hia_owned_native_input_inventory.bind_inventory` checks those
relationships before any product command. Its content inventory is not an
installation receipt.

The new stage then uses these existing normal interfaces:

1. `hia_native_cold_export` with an explicit `--owned-exporter` copy. This
   optional selection requires full bytes equal to the constructed exporter and
   preserves the original two native export modes, request format, sealed input
   descriptors and their 60-second limits. The host export invocation has a
   180-second normal chain owner. The original export receipt is retained; the
   resulting `run` directory is relocated to `owned/project` with that move
   recorded explicitly.
2. The actual original `hia-release-set install` followed by the new installed
   `hia-release-set verify`, both with the original full collection as stdin.
   Each uses the existing 360-second normal chain bound. Every installed member
   is then checked against the complete collection inventory, including modes.
3. The actual newly installed `hia-release-build` with `--compiler`,
   `--cold-report` and `--source` all beneath the new owned tree. The native
   `--timeout-seconds 1800` and its existing 1830-second outer observation are
   retained. Its full receipt must equal the original installed rebuild receipt;
   its complete rebuilt collection must equal the original collection.

The normal `capture_chain_command` owner is reused without changing its
implementation, process-group cleanup, environment or terminal-stream handling.
The stage does not introduce another executable entry fixture, owner,
descriptor-injection protocol, namespace or host security configuration.

## Input layout and physical observations

The content inventory selects `owned/project/source`, six fixed control paths
(including B3, the cold report, source map, two original receipts and exporter),
and every ordinary member below `owned/depot/<collection-sha256>`.
`owned/installation.json` retains the inventory itself. All data are read-only
and executable images retain their original executable mode.

The new output must be separate from both original source roots. Before the
owned rebuild, the observer reads every expected file and checks the actual
closed file set, content, mode, ownership, single-link constraint and physical
identity. It records directory identities as well. Its `finally` block attempts
every owned input and every captured original input even after an earlier
failure, saving all observed discrepancies. The original chain and construction
receipt identities are included. The output capacity check retains 256 MiB
after the complete proposed owned tree and one rebuilt collection; original
per-file, 1 MiB inventory and 512 MiB/384-member collection bounds are unchanged.

## Scope of a result

Successful normal execution establishes that the declared native input paths
used by this invocation are the actual installation-owned files and that their
complete bytes remain unchanged. The host driver still runs from the original
source checkout, which the enclosing normal qualification must observe.
This stage does not attest executed Python code or a whole repository snapshot.

The stage does not make the original source, logs or other paths inaccessible.
Accordingly, `origin_unavailability_observed` and
`isolated_independence_qualified` remain **false**, including after a successful
owned-input rebuild. It does not declare whole delivery, Worker activation or a
general sandbox guarantee. Those obligations require their own real normal
observations; neither the inventory nor this new receipt supplies them.

The five source-data controls use explicit command test doubles with inert
ASCII image buffers. They cover owned argv and complete receipt binding,
preservation of the original receipt after a new-command failure, complete
final observations after multiple missing inputs, pre-materialization receipt
commitments, and rejection of altered layouts or overlapping outputs. These
controls do not compile, export, install or execute any image.

## Source and generation order

This optional host callsite is a new source candidate. It does not inherit the
normal package or cold qualifications of its parent. The ordinary current-Core
prepare must first generate its actual plans, metadata and native support using
the matching producer inputs. The resulting source must then be frozen with
the package reader unbound and the two generated package data files absent;
the normal package author/check/eight full-source methods bind the final tree.
Construction, export and the complete cold/ordinary chain use that resulting
source. This appended stage requires the real completed chain receipt from
that same run. No support identity or earlier receipt may be edited to break
this dependency order.
