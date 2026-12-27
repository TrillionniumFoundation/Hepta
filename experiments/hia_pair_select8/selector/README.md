# Native selector for a pair of unsigned registers

[The selector](pair_selector.hepta) consumes v9 Core JSON and produces two
bytes. The first byte is 0 through 5 for eq, ne, lt, le, gt and ge. The second
is 0 if the true branch selects the first parameter and 1 if it selects the
second. The x86-64 and AArch64 encoders use the same descriptor.

The [recorded Linux run](native_selector.json) used the compiler qualified at
`e34644b877621cb6e549c15f2cfd2f894d1b24ae`. The native compiler B3 built
both the existing assembly frontend and this selector under two initial
workspace fills. Each build pair had to agree exactly. The frontend is a
303,074-byte flat x86-64 image. The selector is a 156,024-byte static Linux
x86-64 executable. The selector source is independently pinned outside this
cold compiler's source manifest.

## Accepted program

The parser recognizes objects by their keys, independent of order. It requires
every field exactly once and rejects unknown fields. Arrays have fixed order
and arity. It accepts JSON whitespace and unescaped ASCII identifiers of
1–128 bytes. The first character must be a letter or underscore. Later
characters can also be digits. It rejects the reserved `__hia_` prefix,
reserved runtime and loader entry names, JSON escapes and trailing data.

The root must specify a v9 module with one explicit export. The exported
function must take two u32 arguments, return one u32 and declare no effects.
Its only block must reproduce the entry name and both parameter names and
types. The first operation compares the two original arguments in their
declared order and defines a bool. The second selects the two arguments
using that exact predicate and defines a u32. Both attribute objects are
empty. The block returns that exact u32 definition.

The source scanner records byte spans for 17 identifiers. It compares both
lengths and all bytes when resolving references. The two parameter names and
two result definitions must be distinct. No identifier spelling, complete
source hash or absolute input offset determines the descriptor. The scanner
accepts up to 8,192 input bytes and needs 57 writable scratch bytes. Both
output stores occur after the final identity checks. The supplied CLI returns
exit 2 and no output for a rejected graph.

## What ran

The [driver](native_selector.py) sends original assembly to the native frontend.
It passes the resulting JSON directly to a freshly executed sealed selector.
Only then does the hosted verifier independently check that JSON, reassemble
the original source and compare the canonical Core and the derived descriptor.
A descriptor match alone cannot authorize a different source graph.

* 36 valid assemblies cover all 12 descriptors under three naming schemes,
  including identifiers with a shared 127-byte prefix.
* Each returned JSON document also runs in canonical order and in a
  space-indented representation. One input padded to the 8,192-byte limit
  brings the total to 109 native acceptances.
* Eight out-of-profile assemblies go through the actual native frontend.
  Their emitted JSON and 102 further malformed or unsupported inputs must all
  be refused. The tests include duplicate keys, wrong definitions, stale
  references, truncated documents and an oversized wire.
* The independent Core VM tests exercise output and scratch limits, dirty
  initial buffers, failed-graph output preservation, renamed identifiers and
  both branch directions. The authoring test regenerates the exact HIA source.

## Reproduce

Use the trusted Linux x86-64 environment and successful same-source cold
replay described in [the cold compiler check](../COLD_NATIVE.md). Keep its
evidence in place and use the report digest captured at qualification time.
Run from the repository root.

```sh
d=experiments/hia_pair_select8/selector
python -I -B "$d/generate_selector.py" | cmp "$d/pair_selector.hepta" -
python -I -B "$d/test_selector.py" -v
python -I -B "$d/native_selector.py" --cold "$COLD" --cold-sha256 "$COLD_SHA256" > local-selector.json
```

[The authoring aid](generate_selector.py) describes the field grammar,
reference rules and scanner, then renders HIA with the repository's existing
SSA builder. B3 reads the resulting HIA bytes. The native selector performs
the parse and emits the descriptor itself. Replaying a different cold
qualification changes the outer and nested report digests.

The check still trusts the local checkout, Python supervision, process and
memory isolation of the host, observer, compiler, OS and hosted verifier.
It supplies evidence for one small program shape. It does not establish
compiler correctness, sandboxing, other Core operations, independent
deployment authority, or that either target leaf was built or executed.
