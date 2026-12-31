# Locked local HIA module packages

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

## Package format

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

## Path and input bounds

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
with descriptor-relative no-follow file operations. The explicitly selected native
graph remains a Linux x86-64 hosted dependency; build targets are Linux x86-64
and Linux AArch64. This does not claim native graph execution on AArch64.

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

## Dependency lock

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
bounded build deadline and publication policy apply. The x86-64 shared-library
route uses the selected system linker. Linux AArch64 selects the existing direct
A64 backend and accepts only `object`; it keeps every linked function and call,
uses no external linker, and rejects a non-default `linker` argument before graph
entry. Its publication and independent re-emission use the same absolute build
deadline. Mac and Android module targets remain explicitly rejected rather than
being adapted to their separate one-function, no-call v8 profiles.

The manifest target, each module interface and the command-line `--target` must
agree. A multi-target interface retains its complete target list in the lock and
receipt. No package source, implicit search path or context can choose a backend
or enlarge the target ABI. Receipts bind package and lock identities,
typed and legacy workspace identities, the selected native graph image, linked
Core, object and published artifact. Building does not execute the generated
program or grant deployment authority.

## Command line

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

## Original source diagnostics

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

## Verification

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
