# Distinguishing surface and Core versions

Use the checkout and environment from [README.md](README.md). Run from
this directory, with `bridge.py`, `qualify.py` and `author.hepta` present.

```sh
python3 -IB versions.py "$ROOT" "$G3"
```

The test keeps the same small, fixed buffer-ABI program and constructs
separate inputs for Core v1 through v10. For each version it submits a
primitive JSON program, explicit v1 assembly and compact v2 assembly.
`hia-asm.v2` selects a spelling. `hepta.hia.program.v9` selects a primitive
Core schema. The numbers have separate meanings.

| Consumer | Versions expected for this one example |
| --- | --- |
| Hosted primitive JSON verifier | v1 through v9 |
| Hosted v1 and v2 assembly admission | v6 through v9 |
| Native assembly frontend followed by selfhost | v8 and v9 |
| Pinned G3 flat assembler | v8 and v9 |

The hosted verifier must produce byte-identical Core for all accepted
spellings at a given version. For the direct native check, G3 rebuilds
`examples/hia_bootstrap/assembly_v2_frontend.hepta` and
`examples/hia_bootstrap/selfhost.hepta`. The test pins both inputs and
outputs, then passes the fixed examples through their three-buffer
entries and compares against separate `flat assemble` invocations.
The script runs the two compilers. It never executes a resulting sample.
A positive native case requires the pinned 328-byte result. Refusals
distinguish a frontend failure, a compiler failure and the CLI exit status.
Each row shows how far its particular spelling traveled.

These checks provide a reproducible version boundary for the sample.
The selfhost target supports a narrower ABI and instruction profile than
the full hosted language. Admission of another program still needs its
own checks. No request is automatically upgraded across Core versions.

[Linux results](versions.json) matched the table. A client should keep
the surface, Core, ABI and selected backend in separate fields. If an
older Core is not admitted, return that result or ask the caller to
select a documented migration. Preserve the original and compare its
semantics under the original version before using any replacement.
