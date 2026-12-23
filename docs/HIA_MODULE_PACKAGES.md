# Local module packages and exact locks

The local package adapter expands explicit source files into the existing
`hepta.hia.module-workspace.v1` document. An Agent can submit its
`module-workspace.json` using the existing `module-workspace-json.v1` import
when the installed Typed producer is selected. Source syntax, primitive Core,
the native module graph and the twelve-tool Runtime contract stay on their
existing routes.

## Package declaration

A package uses schema `hepta.hia.module-package.v1`, an ASCII name, one exact
numeric `major.minor.patch` version, ordered modules and explicit dependencies.
For example, the application manifest is:

~~~json
{
  "schema": "hepta.hia.module-package.v1",
  "name": "application",
  "version": "1.0.0",
  "modules": [
    {"core": "src/app.core.json", "interface": "src/app.interface.json"}
  ],
  "dependencies": [
    {"name": "arithmetic", "version": "2.1.0", "manifest": "packages/arithmetic.json"}
  ]
}
~~~

Every file path, including paths inside dependency manifests, is relative to
the caller's one explicit project root. Paths are canonical POSIX names; there
is no implicit search path, registry lookup, version-range selection or network
fetch. Relocating the complete root preserves the lock and generated workspace.
Dependencies are traversed in sorted identity order before their dependents;
each package preserves its declared module order. One package name selects one
provider manifest. Cycles, duplicate dependencies, namespace collisions and
name/version mismatches are rejected. Module imports may name only namespaces
owned by their package or by an explicitly declared direct dependency; a
transitive or unrelated package in the same closure does not grant visibility.
The native graph still resolves actual function symbols and their contracts.

Each module provides the original primitive Core JSON and its explicit
`module-interface.v1` JSON. The interface's target, ordered types, effects and
returned-loan positions keep their existing meaning. The initial package
profile uses the existing Linux x86-64 interface target and admits at most
64 packages, 64 modules and the original workspace byte bound.

## Generate and enforce a lock

~~~sh
python -B tools/hia_module_package.py lock \
  --root /absolute/project \
  --manifest package.json --entry app \
  --target x86_64-unknown-linux-gnu \
  --output /absolute/new-lock-export

python -B tools/hia_module_package.py resolve \
  --root /absolute/project \
  --manifest package.json --entry app \
  --target x86_64-unknown-linux-gnu \
  --lock /absolute/new-lock-export/package-lock.json \
  --output /absolute/new-locked-export
~~~

Both output directories must be new. Each contains the generated workspace,
canonical lock, resolution report and every captured input's exact original
bytes in a bounded JSON byte store. A supplied lock is also retained without
normalizing its original spelling. The final resolution report is written and fsynced under a temporary name,
then installed exclusively after all output files are independently reread.
The requested parent/output directory identities are checked before and after
installation and directory fsync. Observed failures stay failed and retain
partial evidence; cleanup removes this invocation's final record when possible.
A process failure or crash is not a completed export even if files remain.
Record presence alone does not establish successful execution or durability;
retain the actual command's complete successful process result.

The lock binds the root manifest, selected entry module and target/interface
profile, the complete dependency inventory, every original file's size and
SHA-256, and the exact generated workspace. The parser rejects duplicate JSON
keys. A changed manifest is rejected before following its new paths, and an
unlisted file is rejected before opening it. Files are opened through a pinned
root descriptor with no-follow checks on every component; symlinks, hardlinks,
FIFOs and files over the original limits are rejected. Every captured file is
rechecked for byte and identity changes before resolution returns.

These observations bind captured inputs. They do not promise an atomic snapshot
of a concurrently edited project or authenticate a package publisher. A caller
that deliberately accepts changed sources creates and reviews a new lock.

## Public API and native admission

The lazy Core APIs are:

- `resolve_module_package(root, manifest, entry=..., target=..., lockfile=...)`
- `link_module_package(root, manifest, entry=..., target=..., lockfile=..., native=...)`

Resolution returns immutable workspace, lock and report bytes plus the original
input byte records. Its status is `RESOLVED_UNADMITTED`, with zero native graph
calls and no execution authority. Package metadata alone does not validate
program bodies.

Linking requires an explicit complete lock and an administrator-selected
`NativeCoreModuleGraph`. It passes the captured workspace into the existing
linker exactly once, preserving native symbol visibility/dependency checks,
whole-Core admission and optional structural provenance. A self-consistent new
lock around invalid Core still fails those checks. The returned link report
also binds the package resolution and canonical lock.

The package adapter performs local input capture in the hosted layer. It does
not add filesystem access to an MCP import, select native helpers or execute
the generated ELF. Cross-module nominal types, other target ABIs, remote package
distribution and HIA ownership of filesystem acquisition require their own
implementation and qualification.

## Validation

`tests.test_hia_module_package.ModulePackageSourceTests` checks deterministic
relocation, exact versions, lock drift and rebinding, unused files, target and
profile binding, cycles, duplicate namespaces, Unicode paths/CRLF retention,
filesystem substitution and bounded reads. CLI controls verify exact exports
and refusal to overwrite an existing output directory.

`NativeModulePackageTests` compiles the unchanged graph owner with an actual
HIA seed, observes the one real graph call, compares the exact admitted Core
with the existing workspace entry point, and checks that invalid Core remains
rejected. This is functional native-owner validation; it is separate from cold
self-host qualification and installed Rust MCP delivery.
