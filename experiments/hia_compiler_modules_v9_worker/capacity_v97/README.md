# Explicit capacity-v97 installation

This separately versioned development profile pins artifacts captured from
published Core 4ebd420c5fcfd02aaea60bd2763d46b27d779890. Its original
development capture completed four owner and ten module-compilation calls;
the final generated compiler image was not executed. The expanded source
requires its own cold, formal installation and Runtime qualification.

The administrator selects one of two profiles:

| Profile | Paired installation | Internal helper |
| --- | --- | --- |
| `module-built-classic-v9-capacity-v97-object-development-v1` | `module-manifest.json` and exact SHA-256 | None |
| `module-built-classic-v9-capacity-v97-native-core-object-development-v1` | `module-core-manifest.json` and exact SHA-256 | The single Core helper in that installation's actual `core-helpers.json` |

Worker arguments remain `--selfhost-compiler-manifest` and
`--selfhost-compiler-sha256`. External helper, delivery and execution selections
remain incompatible. Public MCP tool arguments cannot choose these profiles.

The new compiler limits are 160 functions, 1600 blocks and 10240 operations.
Its complete compiler subject still has 126 functions, 1520 blocks and 8057
operations. Fixed module owners retain their separate 128-function,
1536-block and 8192-operation layout. The generic scalar interface still permits
at most 128 exports. The scope does not itself qualify a capacity boundary.

## Required original build sequence

A data-only capture must first freeze this version's actual four owner images,
four object modules, linked image, descriptor, workspace and payload identities.
Normal source-contract generation and exact-source cold qualification must then
cover the final source. The same-head 4ebd cold and development capture identify the compiler
body and B3 used for these pins. The complete canonical Core has 126 functions,
1520 blocks and 8057 operations, occupying 1170912 bytes with SHA-256
`5c9153719bad39322172d5cf914edbe7a3a016bbbc308c29ab09cac29d636d0c`.
These added files change the Python source closure and require a new final-tree
cold qualification before formal installation.

`build.py` keeps the original 38 fresh calls: 4 owners, 10 compiler calls,
8 successors and 16 installation calls. Each stage retains its 20-second owner
budget, 3-second cleanup, 10-second CPU, 256 MiB address-space and 8 MiB stack
limits. Source, output/workspace, exact-byte, ownership and ECHILD guards remain.
Intermediate report PASS does not replace publication, selection re-open and
exit 0. `build_core_profile.py` consumes that actual installation and performs
the original single Core-owner compilation, publishing a new Core manifest and
one-helper bundle. The helper pin must come from its actual bytes.

Bridge, admission, Core, both Worker observers and capacity boundaries must use
those new manifests with the same final source. The ordinary MCP observer also
requires a qualified matching Runtime release, exact source-pair identities and
new word/complete-object observations. Its source CLI is `--hepta`, not an
`--hia-repo` alias. Existing rejection, restart/replay, SSH ownership and cleanup
checks remain. The producer stays development-only and object-only; default
selection, old pins and target-execution authority do not change.
