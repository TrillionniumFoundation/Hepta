# General raw UTF-8 half-open source range projection (explicit HIA experiment)

This component addresses the raw numeric position owner of
`hepta/hia_assembly_source_positions.py:decode_positions`, not the
assembly grammar, structural-path/flag decoder, ASCII/JSON labels,
or admission. The original `_coordinates` accepts all strictly valid
UTF-8 within the decoder's 1 MiB raw input cap. Unlike the strict
assembly physical preflight of #1721/#1737, C0 controls, BOM and bare
CR are ordinary scalar bytes here; LF alone resets the one-based
column. There is no 16,384-line or line-length limit in this raw
position protocol. This is not a relaxation of assembly source
admission; the two separate original owners remain mandatory.

The six pure HIA v8 exports produce the original packed
`(one-based line << 32) | one-based scalar column` boundary words;
UTF-8 continuation interiors are zero. The half-open range projector
checks `0 <= start <= end <= size <= 1 MiB`, nonzero packed boundaries
and ordered geometry, emits the four exact original line/column
fields (zero on invalid geometry), and independently tests the
record's declared start line. A source's raw state and its packed
endpoint words are unauthenticated values; the host relays raw
bytes, exact byte offsets and actually observed endpoint words.
The host does not calculate native geometry. Partial observations
on refused raw streams are discarded. Original full record,
grammar and Core validation is not replaced.

Actual direct B3 from exact #1702 original admitted cold PASS report
`90b14348693b194cbdb7b4720207742adfd82ccd77058c61b01353795d24cec5`
compiled unchanged pure source twice to identical native object
`e081cbba0c7703fa89cf348be97143b94539f34431a2d13ddf1b0fe3cc135c35`,
transactional short-output refusal, no external assembler/compiler
for the HIA object. Original clean 20+3 owner passed, GNU ld links
the exact object with no imports, relocations or initialization;
12,093 exact object/linked/live RX bytes before and after, unrelated
sealed inode refused. Eleven literal checked shifts have amounts
under 64; ordinary Core verification remains required.

Independent comparisons to the existing pinned original decoder:
- 3,331,547 actual native calls, 27,914 checked raw boundary words.
- 199 retained streams (179 accepted/20 refused), plus all 11,264
  representative next-byte/suffix streams (802 accepted/10,462 refused).
- 7,220 independently evaluated original synthetic module-record
  probes varying exact start/end/declared line: 2,394 record accepts,
  4,826 refusals; 3,106 valid geometries and 4,114 refused geometries.
  The module record's ASCII value is empty and all structural fields
  are otherwise valid, isolating the original span/declared-line
  semantics. Duplicate/repeated structural paths are not inferred.
- 1,508 exact range projections corresponding to actual ordinary
  v1/v2 admitted source-map nodes, preserving all four coordinates.
- Actual >16,384 raw line length/count valid, exact 1 MiB of ASCII
  and exact 1 MiB of LF accepted with sampled boundary observations
  and complete byte step traversal; 1,048,577 bytes refused.
  Full-width malformed selector/state/size/endpoint/line controls.

The first observer reached post-call identity then failed closed:
a local synthetic-string variable shadowed the immutable RX reference
used by the final comparison. The original failed owner and stderr
hashes remain recorded. Only the observer variable name changed;
the exact same B3 object and source were independently re-emitted
and the entire observer passed from a fresh output directory.
No prior failed report is promoted to PASS.

Reproduce with Python 3.12:
```
python3.12 -I -S -B author.py --source-root <exact1702> --check
python3.12 -I -S -B qualify.py build --source-root <exact1702> \
    --coordinate-reference <exact1721-experiment> \
    --compiler <exact admitted B3> --cold-report <original PASS> \
    --output <fresh directory>
```

This is historical exact #1702 B3 custody and a separate pure source
experiment, not cold qualification of the added tree or current
combined owner. No default routing, installed/agent/service/production
qualification, universal machine proof, or whole HIA closure claim.
