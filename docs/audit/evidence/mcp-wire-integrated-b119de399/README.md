# Integrated native MCP wire controls

The observed source is `b119de3996666a2c840c1e382ee24ef2cfdf92cb`, tree
`45a8ea9d69efb1cc843b1b5937e9d2749b267c2b`. It integrates the production
whole-wire admission change from `4af1a0814eb171ef727da438334d8d85398ec84d`
onto `1b417e72138fe9bd6a43ab1b5fbb4a44a51aabad`.

The first normal component build refused the unchanged SDK source because its
ordinary author had already changed the shared eight-byte reader. That failure
and its process cleanup receipt are retained. Both SDK sources and the stdio
and HTTP session sources were then regenerated using their existing ordinary
authors; no author check, buffer limit, original fixture, or timeout was relaxed.

## Actual observations

The existing component qualifier rebuilt the SDK and both session images with
the explicit flat native compiler whose SHA256 is
`6a36d0579215aa5be10caa52c1de632589e5a25003d7ac58dea6936b60d8c2d3`.
The `legacy14` profile passed its original 76 observations. The default
`job-control-v1` profile passed its original 80 observations. These include all
eleven HIA tool descriptors, duplicate keys, exact and over-limit HIA wires,
original escaped ID and argument spans, resources, HTTP BOM rejection, and the
independent history and job-control dispatch policies. Complete RX image bytes,
input bytes, and output/workspace tail guards were checked before and after
native execution. Consumers loaded no `hepta` or `tools` translator modules.

An independent comparison compiled the two original session sources from
`1b417e72138fe9bd6a43ab1b5fbb4a44a51aabad` with the same compiler. Both old
sessions actually dispatched three invalid HIA wires: duplicate argument keys,
a tool wire above 8 MiB, and duplicate resource-envelope keys. All six bad
dispatch observations and their full input bytes are retained. The updated
sessions refuse these three classes of invalid input in the current component
campaign.

Each build, consumer, and baseline comparison kept the original 120-second
process-owner limit, 3-second cleanup limit, and 20-second per-compile limit.
Every owner completed and confirmed descendant cleanup. Source and compiler
bytes remained unchanged during the successful component campaign.

## Reproduction and scope

For each explicitly selected SDK profile, use the normal tool in a clean copy
of the observed source with a new output directory:

```sh
python3 -I -S -B tools/qualify_hia_mcp_whole_wire_admission.py build \
  --compiler /absolute/path/to/verified/compiler.image.bin \
  --compiler-sha256 6a36d0579215aa5be10caa52c1de632589e5a25003d7ac58dea6936b60d8c2d3 \
  --sdk-profile job-control-v1 --output /absolute/new/build
python3 -I -S -B tools/qualify_hia_mcp_whole_wire_admission.py consume \
  --manifest /absolute/new/build/build.json --output /absolute/new/consumer
```

`observations.tar.gz` retains the exact inputs, flat images, native receipts,
process-owner receipts, initial failure, and actual orchestration scripts.
Verify its digest from `CAPSULE.json`, then require the exact member set and all
member lengths and digests before extracting any input. The retained scripts
record their original physical paths; they are provenance, not a portable
installation procedure.

This is finite native component evidence. No complete MCP service, job bridge,
business owner, HTTP product, release, or installation was qualified by this
campaign. The original 1146-case protocol qualifier, independent reader, corpus,
and frozen profiles remain byte-identical to the integration baseline. Its old
failed result is retained by the original evidence commit and is not replaced
by these component observations. Full protocol and release qualification must
run against the newly constructed complete product and its matching source.
