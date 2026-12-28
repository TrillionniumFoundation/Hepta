# Explicit compiler bootstrap with a public f0

An operator with a trusted Linux x86-64 installation can request one complete
compiler object. The hosted `hia --bootstrap` mode is selected before the
ordinary action parser. A selected native CLI keeps control of all dispatch
and cannot fall back to this mode. The fifteen ordinary actions, the Agent
catalog, `hia_emit`, and its scalar export policy remain unchanged. There is
one installed console command, `hia`.

## Fixed input

The producer checkout must be a clean copy of
[93bea8c](https://github.com/TrillionniumFoundation/Hepta/tree/93bea8ccc50e7114404e6299920811e754cd39bd).
Install the CLI containing this document separately. Keep the complete
original M3 installation, its source checkout and all generation evidence at
their original absolute paths. Select the outer
`module-generation-json-core-manifest.json` with its independently recorded
SHA-256. The [generation instructions](../experiments/hia_compiler_modules_v9_generations/README.md)
describe the three installation layers and the predecessor checks.

Only the reviewed bootstrap source with its explicit `selfhost_elf` module
label is accepted. There is no source, target, plan, custom symbol list,
shared-library or execution option. This profile does not accept the
eight-scalar-export Worker object. Its public f0 uses the fixed SysV AMD64
source, output and workspace pointer/length pairs and a zero-extended u32
return. The presence of a symbol grants no permission to call it.

## Direct Python API

```python
from hepta.hia_public_f0 import emit_public_f0, recheck_public_f0

data, receipt = emit_public_f0(
    checkout=producer_checkout,
    manifest=installed_json_core_manifest,
    manifest_sha256=operator_pin,
)
assert receipt["publication"] is None
assert recheck_public_f0(data) == receipt["object"]
```

The API returns bytes in memory. Only explicitly passing `output=path`
requests a new local .o file. The caller supplies an existing trusted
directory. All existing targets, symlink aliases and output under the producer
checkout or selected installation directory are refused. The standalone
rechecker requires the full pinned ELF, checks its symbol inventory and
complete text, and consumes no prior permission or receipt.

## Explicit local CLI

```sh
hia --bootstrap emit-public-f0 --checkout "$ROOT" --manifest "$MANIFEST" \
    --manifest-sha256 "$PIN" -o "$OUT/compiler.o"
hia --bootstrap recheck-public-f0 "$OUT/compiler.o"
```

The source-tree research CLI accepts the same subcommands via
`python -B -m tools.hia_core_reference` without the startup flag.
The producer runs in isolated, no-site processes. Its original M3 selector,
HIAAgentService artifact intake, native JSON owners and native Core checker
are used before the sealed M3 CLI consumes canonical Core. A dedicated owner
retains the 45-second child and three-second cleanup limits. The supervisor
requires complete process cleanup, native admission and full ELF agreement
with the installed M3 slot. The caller checks the immutable bytes again
before any explicit no-replace publication. Temporary per-call state is
removed. Python remains responsible for setup, lifetime, checks and file I/O.

## Reproduction and limits

The accepted ET_REL has 628,688 bytes, exactly one export `f0`, no undefined
symbols and 628,108 text bytes. Its SHA-256 is
`223fbfbb92e1c1f3eabdef1fb3ba9bef935cd046fe269c6787c90ce60fee3daa`.
The Python API, the installed wheel and both source CLI routes were tested
with a fresh M3 JSON/Core installation. Rejection tests are available via
`python -B -m unittest tests.test_hia_public_f0`. This profile has no target
execution, adoption, automatic release, Rust MCP integration or general
compiler-correctness claim.
