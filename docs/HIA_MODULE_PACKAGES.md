# Local HIA module packages

Two explicit local formats coexist. Select their API and schema together;
neither entry point guesses a format from its fields or silently converts the
other format's manifest or lock.

| Input and API | Explicit schema | Lock semantics |
| --- | --- | --- |
| Mixed source package: `hepta.hia_module_package` | `hepta.hia.module-package.v1` | Creating the lock invokes the selected native graph and whole-Core admission. |
| Exact-version dependency graph: `hepta.hia_module_package_resolution` | `hepta.hia.package-graph.v1` | Resolution captures files and dependencies; the returned workspace remains `RESOLVED_UNADMITTED` until explicit native linking. |

The source-package CLI is `python -m hepta.hia_module_package`. The dependency-graph
CLI is `python -B tools/hia_module_package.py`. Their different flags select the
corresponding explicit API; package data does not select a native executable.

## Native graph checked source packages


`python -m hepta.hia_module_package` turns an explicit directory of HIA module
sources into the existing typed module workspace. It creates a dependency lock,
checks that lock again, exports admitted linked Core, or builds an ELF object or
shared library through the existing direct machine backend. The public Python
entry points are in `hepta.hia_module_package`.

This is a hosted filesystem and syntax adapter. The selected HIA native graph
still resolves imports, visibility, collisions and dependency order. Whole-Core
admission still checks the resolved program's types, effects, ownership and loans;
the existing interface checker compares declared signatures with those actual
bodies. Creating a lock runs these checks too. A collection of file hashes alone
does not qualify as an admitted package.

### Package format

The manifest uses `hepta.hia.module-package.v1` and has exactly four fields:
`schema`, `target`, `entry`, `modules`. Each ordered module has exactly `path`,
`format`, `interface`. A module source is explicit `core-json`, `hia-asm.v1` or
`hia-asm.v2`; extension guessing is not used. Assembly sources must declare the
same header as their manifest format. They retain the ordinary parser's bounds.
The parsed source has exactly `schema`, `module`, `functions`; module visibility
comes from the interface rather than a second source-level `exports` list.

Each `interface` is the existing `hepta.hia.module-interface.v1` record, including
exact types, effect sets and returned-loan parameter positions. Its namespace and
Core schema must match its source. Every module uses the same primitive Core
version, as required by the existing native graph. There is no implicit version
upgrade, nominal-type linker, inferred interface, search path, network fetch,
package version solver or glob expansion. All dependencies must be present in
the manifest. Missing, private or cyclic imports fail under the native graph's
unchanged rules.

For example, create `src/app.hepta`:

```text
hia-asm.v2 hepta.hia.program.v8 app
fn work(a:u32) -> (u32) effects() entry(entry)
block entry(*)
  result:u32 = call use(a)
  ret(result)
end
```

Create `src/lib.hepta`:

```text
hia-asm.v2 hepta.hia.program.v8 lib
fn work(a:u32) -> (u32) effects() entry(entry)
block entry(*)
  one:u32 = const 1
  result:u32 = int.add.wrap(a,one)
  ret(result)
end
```

The caller intentionally contains an unresolved import alias. The loader parses
its syntax, invokes the native graph, then admits the entire linked Core. It does
not pretend that the open source passed standalone admission.

Create `hia.package.json` in the parent of `src`:

```json
{
  "schema": "hepta.hia.module-package.v1",
  "target": "x86_64-unknown-linux-gnu",
  "entry": "app",
  "modules": [
    {
      "path": "src/app.hepta",
      "format": "hia-asm.v2",
      "interface": {
        "schema": "hepta.hia.module-interface.v1",
        "namespace": "app",
        "core_schema": "hepta.hia.program.v8",
        "targets": ["x86_64-unknown-linux-gnu"],
        "imports": [
          {
            "alias": "use", "namespace": "lib", "symbol": "work",
            "params": ["u32"], "results": ["u32"],
            "effects": [], "return_loans": [null]
          }
        ],
        "exports": [
          {
            "symbol": "work", "params": ["u32"], "results": ["u32"],
            "effects": [], "return_loans": [null]
          }
        ]
      }
    },
    {
      "path": "src/lib.hepta",
      "format": "hia-asm.v2",
      "interface": {
        "schema": "hepta.hia.module-interface.v1",
        "namespace": "lib",
        "core_schema": "hepta.hia.program.v8",
        "targets": ["x86_64-unknown-linux-gnu"],
        "imports": [],
        "exports": [
          {
            "symbol": "work", "params": ["u32"], "results": ["u32"],
            "effects": [], "return_loans": [null]
          }
        ]
      }
    }
  ]
}
```

### Path and input bounds

The API takes an explicit absolute directory. The CLI resolves its explicit
`--directory` argument against the current working directory. All paths inside
the manifest and lock are canonical relative POSIX paths: at most 4096 ASCII
characters, at most 32 components, and at most 255 characters per component.
Components contain letters, digits, `_`, `-` and `.`; the components `.` and `..`
are forbidden. Absolute paths, empty components, backslashes and drive prefixes
are rejected. No path normalization changes their meaning.

Reads are anchored to a directory descriptor. Each interior directory and the
final file are opened without following symlinks. Inputs must be ordinary files
with one filesystem link. Hardlinks, aliases of the same inode, FIFOs, devices,
duplicate module paths and duplicate namespaces are rejected. The selected root
must itself be an ordinary directory rather than a symlink. This requires a host
with descriptor-relative no-follow file operations; the current build target and
native graph are Linux x86-64.

A package has 1–64 modules. Its manifest and all listed source bytes together may
not exceed 8 MiB. Each source also obeys its own existing Core or assembly limits.
The expanded workspace obeys the existing 8 MiB workspace limit and native graph
function/import/call limits. Strict JSON decoding rejects duplicate fields and
applies the existing node/depth bounds before materializing values.

The loader captures every file once, checks metadata across each read, and
rereads the manifest and source files after native graph resolution and Core
admission. A change during this interval fails before direct emission. The
admitted snapshot remains the exact input to the later build. This does not lock
files against future edits or claim that the directory remains unchanged after
the snapshot check; the next checked invocation will reject such edits against
the old lock.

### Dependency lock

`create_module_package_lock(directory, package_path, *, native, target)` returns
`(lock, receipt)` and writes no files. The lock has exactly these fields:

| Field | Meaning |
| --- | --- |
| `schema` | `hepta.hia.module-package-lock.v1` |
| `package` | Exact manifest relative path, byte count and SHA-256 |
| `target` | Explicit selected target |
| `sources` | Ordered path, format, namespace, byte count and SHA-256 for every source |
| `workspace_sha256` | Exact deterministic typed workspace bytes |
| `linked_core_sha256` | Canonical Core admitted after the actual native graph and contract checks |

No absolute root path, timestamp or inode appears in the lock. Identical package
bytes yield the same lock when relocated to another valid directory. Source
comments and whitespace are part of the source identity; changing them requires
an explicit new lock even if the admitted Core is unchanged. Order is explicit
and retained. SHA-256 identities bind bytes; they are not signatures, publisher
authentication, a semantic equivalence proof or a machine safety proof.

`link_locked_module_package(directory, lock, *, native, target,
include_provenance=False)` returns `(VerifiedProgram, receipt)`. The lock may be a
dictionary or strict JSON text/bytes. Package, source inventory and workspace
mismatches are rejected before entering the native graph. The graph and whole
Core then run again, and their canonical result must equal `linked_core_sha256`.
There is no admission cache or automatic lock update. Optional provenance uses
the existing structural module-origin protocol.

`build_locked_module_package(directory, lock, output, *, native, target,
kind="object", linker="ld", timeout_seconds=60)` builds that exact admitted
snapshot. Graph resolution runs once per build. The existing direct emitter,
bounded build deadline and publication policy apply; the shared-library route
uses the selected system linker. Receipts bind package and lock identities,
typed and legacy workspace identities, the selected native graph image, linked
Core, object and published artifact. Building does not execute the generated
program or grant deployment authority.

### Command line

First select a graph artifact built with the existing procedure in
`HIA_CORE_MODULE_GRAPH.md`. The CLI requires its installed manifest and a
separate explicit pin. `installed_module_graph` checks the manifest's source
identity and image hash; the CLI compares its pin with the manifest bytes that
were actually loaded. The package cannot choose this executable. Trust in the
selected implementation and the process that produced it remains the operator's
responsibility.

In this example, set `HIA_PACKAGE_DIRECTORY` to the directory containing the
manifest above and `HIA_GRAPH_MANIFEST` to the already selected graph manifest.
Compute or independently check `HIA_GRAPH_PIN` for that selected artifact:

```sh
HIA_PACKAGE_DIRECTORY=/absolute/path/to/package
HIA_GRAPH_MANIFEST=/qualified/module-graph/manifest.json
HIA_GRAPH_PIN=$(sha256sum "$HIA_GRAPH_MANIFEST" | cut -d ' ' -f 1)

python -B -m hepta.hia_module_package lock \
  --directory "$HIA_PACKAGE_DIRECTORY" \
  --graph-manifest "$HIA_GRAPH_MANIFEST" --graph-manifest-sha256 "$HIA_GRAPH_PIN" \
  > "$HIA_PACKAGE_DIRECTORY/hia.lock.json"

python -B -m hepta.hia_module_package check \
  --directory "$HIA_PACKAGE_DIRECTORY" \
  --graph-manifest "$HIA_GRAPH_MANIFEST" --graph-manifest-sha256 "$HIA_GRAPH_PIN"

python -B -m hepta.hia_module_package core \
  --directory "$HIA_PACKAGE_DIRECTORY" \
  --graph-manifest "$HIA_GRAPH_MANIFEST" --graph-manifest-sha256 "$HIA_GRAPH_PIN" \
  > /new/linked.core.json

python -B -m hepta.hia_module_package build \
  --directory "$HIA_PACKAGE_DIRECTORY" --kind object --output /new/program.o \
  --graph-manifest "$HIA_GRAPH_MANIFEST" --graph-manifest-sha256 "$HIA_GRAPH_PIN"
```

`--package` and `--lock` override the relative default names `hia.package.json`
and `hia.lock.json`. `lock` emits only the admitted lock to stdout; `check` and
`build` emit receipts; `core` emits canonical linked Core JSON. A rejected
operation exits with status 2 and a structured error on stderr. Lock publication
is explicit: the shell redirection shown above is an operator action and can
replace an existing lock. Use a new filename when the prior lock must remain for
review. Output artifacts use the existing build publication rules.

The package schema is not an additional MCP import format. Agents can use this
explicit local tool and import its exported Core through the existing `core-json`
route. The typed workspace MCP producer continues accepting its existing JSON
formats. Its availability, selection, compilation scope and execution authority
remain separate from this local package adapter.

### Original source diagnostics

The ordinary `create_module_package_lock`, `link_locked_module_package` and
`build_locked_module_package` paths retain original module text locations. The
loader captures them during the same parse used to construct the workspace; it
does not reparse a rejected program or use generated canonical assembly to
reconstruct positions.

For a semantic refusal, the existing graph/Core adapter must supply its actual
`workspace_origin`. The package adapter checks its typed workspace byte identity,
module namespace/index, original function name/index and structural path against
the retained source tree. It then uses the existing diagnostic locator with the
original function context. The exception's original error code and linked Core
context are preserved. Source names in error messages are never used to select
a file, and absent or inconsistent checker coordinates do not acquire guessed
locations.

An ordinary language exception can be rendered with
`hepta.hia_diagnostics.program_diagnostic(error)`. The richer
`hepta.hia_module_package_diagnostics.package_diagnostic(error)` also serializes
source decoder/framing refusals and the package input identity. The CLI includes
this record as `diagnostic` in its usual stderr rejection JSON; it still exits 2
and does not emit an admitted Core or artifact on stdout.

Assembly diagnostics preserve the original UTF-8 bytes and CRLF line endings.
Columns count Unicode code points starting at one, and byte offsets count UTF-8
bytes starting at zero with an exclusive end. `source_sha256` and `source_bytes`
identify the captured module file. The original workspace-input identities remain
under `core_location.workspace_origin.inputs`. The additional
`hepta.hia.module-package-source-origin.v1` record binds the manifest bytes,
source path/format/bytes, original module index and source Core path. Related
loan/SSA locations come from the actual checker's related values and the same
module's parse, including returned-loan errors across module boundaries.

Locations identify the actual checker refusal site. For example, the existing
checker compares accumulated effects in its block-finishing phase, so a missing
effect is reported at that phase's terminator; this adapter does not relabel it
as a guessed earlier instruction. A source change during graph execution does
not replace the captured bytes behind an earlier Core refusal.

Core JSON retains exact file identity and genuine structural paths. Its text
span and line/column are `null`: this adapter does not have a JSON text-span
protocol. Malformed JSON or source/header contract mismatches can name their
captured source file without inventing a Core path or token span. Native graph
refusals which provide no original structural coordinates keep their existing
reason without inferred source locations. Diagnostic records grant no admission,
execution permission or machine safety certificate.

### Verification

```sh
python -B -m unittest tests.test_hia_module_package tests.test_hia_module_package_diagnostics tests.test_hia_module_interface -v
```

The package tests compile the unchanged HIA native graph with an actual compiler
seed, link mixed text/JSON modules, build real ELF objects and shared libraries,
and call the resulting scalar function, including wrapping arithmetic bounds.
They run all four CLI actions as separate processes and reject a changed graph
manifest pin. They also cover relocation determinism, all three source formats,
path ambiguity and traversal, symlinks/hardlinks/FIFOs, duplicate JSON fields,
private/missing/cyclic imports, false interfaces, invalid linked Core, source
mutation, and altered locks before publication. These are functional package
and native graph tests, not a fresh cold self-hosting qualification or a proof
of the backend's complete refinement.

The diagnostic regressions exercise ordinary API and CLI refusals: v1/v2 text,
v8/v9 returned loans, actual effect/type checks, duplicate definitions and live
borrow errors, Unicode/CRLF, invalid UTF-8, mixed JSON/text packages, module and
function reordering, input mutation during the graph, and rejected forged
origins. A forged data lock cannot bypass whole-Core admission. Parse-call and
graph-call observations ensure diagnostics do not replay either operation.

## Exact-version dependency graphs and locks

This profile is `hia.package-graph.local-resolution.v1`. Its manifest, lock,
resolution report and captured-input record use the distinct
`hepta.hia.package-graph.v1`, `hepta.hia.package-graph-lock.v1`,
`hepta.hia.package-graph-resolution.v1` and
`hepta.hia.package-graph-inputs.v1` schemas. Its lazy
`hepta.hia_core_api.resolve_module_package` and `link_module_package` entry
points delegate to `hepta.hia_module_package_resolution`.

Dependency-graph documents previously labelled with the conflicting
`module-package.v1` tag must be deliberately migrated and given a newly
reviewed graph lock. Reusing the source-package tag or either profile's lock
through the other API is rejected before native graph execution.


The local package adapter expands explicit source files into the existing
`hepta.hia.module-workspace.v1` document. An Agent can submit its
`module-workspace.json` using the existing `module-workspace-json.v1` import
when the installed Typed producer is selected. Source syntax, primitive Core,
the native module graph and the twelve-tool Runtime contract stay on their
existing routes.

### Package declaration

A package uses schema `hepta.hia.package-graph.v1`, an ASCII name, one exact
numeric `major.minor.patch` version, ordered modules and explicit dependencies.
For example, the application manifest is:

~~~json
{
  "schema": "hepta.hia.package-graph.v1",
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

### Generate and enforce a lock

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

### Public API and native admission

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

### Validation

`tests.test_hia_module_package_resolution.ModulePackageSourceTests` checks deterministic
relocation, exact versions, lock drift and rebinding, unused files, target and
profile binding, cycles, duplicate namespaces, Unicode paths/CRLF retention,
filesystem substitution and bounded reads. CLI controls verify exact exports
and refusal to overwrite an existing output directory.

`tests.test_hia_module_package_resolution.NativeModulePackageTests` compiles the unchanged graph owner with an actual
HIA seed, observes the one real graph call, compares the exact admitted Core
with the existing workspace entry point, and checks that invalid Core remains
rejected. This is functional native-owner validation; it is separate from cold
self-host qualification and installed Rust MCP delivery.
