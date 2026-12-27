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

## Static review of a larger program

[segments.py](segments.py) is a separate experimental profile. Use it to
check calls, SSA, ownership, effects and loan provenance across ordered units
without manufacturing missing function bodies. Its output is an audit
record. It cannot grant a VerifiedProgram, execute, link or publish. The
earlier bundle.py command continues to require whole-program admission.

```sh
python3 -I -S -B test_segments.py
python3 -I -S -B segments.py review examples/answer.hiaunit examples/twice.hiaunit
python3 -I -S -B segments.py author examples/answer.hiaunit examples/twice.hiaunit > pair.hiaseg
python3 -I -S -B segments.py check pair.hiaseg \
  --expect 463b1d7c0fd2e1dfba3ab036e59292f48006b5187c891fb90540286d0a0a72a9
```

1. Every unit has the same schema, module and complete optional public export
   list. Each contains whole definitions. The input format remains
   hia-asm.v2 or v1. Both are parsed and re-read as canonical v1. The
   entire unit must fit the original syntax and Core decoder budgets.
   The experiment accepts 1–16 units, up to 8 MiB in each aggregate
   (source, Core fragments and envelope), 1,024 definitions and 524,288
   decoded values across fragments. Each repeated header counts.
2. Names have a single owner. The existing reference shape pass checks
   local definitions and the public exports owned there. Global name and
   export coverage are checked independently. The existing immutable
   interface table and body verifier then check every real body against
   every declaration. Recursive calls require no placeholder. This relies
   on the current function-local resource rules and the complete immutable
   callee interface contract. Reassess this profile before adding implicit
   global obligations to Core.
3. A single shared declaration for each imported function includes formal
   parameters, result types, effects and any returned-loan contract.
   Each segment records its exact source, owner range and external call
   counts. Replay recomputes all metadata and compares every envelope byte.
   Boundaries are explicit and affect package identity. They do not affect
   Core identity when the declaration order is preserved. The CLI requires
   an independently obtained Core digest. A caller requiring a particular
   segmentation must additionally pin package_sha256.
4. The ordinary verifier receives the joined canonical wire. Its only
   permitted refusal for this review is E_HIA_LIMIT with a separately
   counted node surplus. The ordinary_verifier field records that result.
   A successful review never permits execution. This host-side tool does
   not change the ordinary verifier, backend, assembler limits or Runtime.
   Run it in an isolated development process on inputs within your resource
   budget. The profile limits do not bound total CPU time or resident memory.

For a failed call, the optional choices command accepts up to eight explicit
replacement identifiers. For example, in a copy of answer.hiaunit change
the reference to twice into absent, then run the following command.

```sh
python3 -I -S -B segments.py choices --candidate absent --candidate twice \
  changed.hiaunit examples/twice.hiaunit
```

Only a marked function reference at the first E_HIA_CALL can be edited.
The response binds the input unit digest, zero-based unit, one-based line
and column and a half-open UTF-8 byte range. Each supplied edit undergoes
the complete review. The result binds the revised unit and Core on success.
Accepted means the static review succeeded for the changed program. It
does not establish intent, semantic equivalence, performance or full Core
admission. The tool never selects a candidate or writes to the source.
