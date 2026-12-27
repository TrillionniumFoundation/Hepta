# HIA assembly bundles

This experimental local tool accepts ordered HIA assembly units for one module.
An author may use v2, including its existing explicit shorthand. The bundle
contains only canonical v1. Each unit begins with the same module name, schema
and optional complete export list. Its functions are in source order and may
call functions in other units, including forward references. Only the complete
program reaches the Core verifier. Incomplete units have no execution authority.

## Try two units

Run from this directory using a trusted checkout and CPython. The final
argument is a Core identity taken independently from the checked example.

```sh
python3 -I -S -B test_bundle.py
python3 -I -S -B bundle.py author examples/answer.hiaunit examples/twice.hiaunit > joined.hiabundle
python3 -I -S -B bundle.py check joined.hiabundle \
  --expect 463b1d7c0fd2e1dfba3ab036e59292f48006b5187c891fb90540286d0a0a72a9
```

Use `export program.json` to encode an existing verified primitive Core.
Use `core joined.hiabundle --expect DIGEST` to write verified canonical Core
bytes to stdout. A trusted caller supplies the expected digest separately.
Treat any digest obtained solely from an untrusted bundle as unapproved.
Neither command links, executes or deploys machine code. No runtime service
or tool catalog is changed.

## What is checked

1. Parse each ordered unit with the existing reference assembly syntax.
   Check header and export agreement, duplicate definitions and aggregate
   limits on function, block, operation and source byte counts. Run the
   existing whole-program verifier on the joined definitions. Recursion
   and resource contracts have exactly the semantics admitted by that verifier.
2. Render v1 in original function order. Start a new canonical unit immediately
   before the next function would exceed the syntax line limit. Repeated headers
   count toward the total byte limit. Reject a function too large for one unit.
   A small multi-input program can become a single canonical unit.
3. Describe each canonical unit by its first function index, definition count,
   exact source, digest and sorted cross-unit imports. Each import identifies
   the provider unit, the complete declared function signature and the number
   of call sites. These are derived records, never evidence in lieu of checking.
4. On read, reparse, reverify, regenerate the unique partition and require exact
   envelope bytes. Reject stale signatures, noncanonical spelling, missing
   definitions, changed order, duplicate JSON keys and an incorrect Core digest.

The format is `hepta.hia.assembly-bundle.v1` in sorted compact UTF-8 JSON with
one trailing LF. The existing single-file parser still applies its 16,384-line
limit. Units keep that limit individually. The complete assembly, including
duplicate headers, must fit within 1 MiB. The encoded envelope must fit the
Core wire budget of 8 MiB. The program must fit every ordinary Core limit.
There is no change to the hosted worker, installed HIA-native front end, or
the supported schemas. Source positions in this representation refer to the
canonical units. Original comments and v2 line numbers are not preserved.
