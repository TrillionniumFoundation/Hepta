# Current phase catalog selection for the independent release reader

The current v96 metadata declares the complete sixty-phase catalog with SHA256
`03a712b9fe260feeb2b87b7768d1a738c028ba32d8cd41deba967666265b9718`.
The independent executable-release reader previously accepted only the retained
C2 catalog, `87686e9a518a7eec49575526e030ba8065910a50f183cb28154b55b5a429a36b`.
The catalogs have the same ordered sixty records and 479890 nodes; the sole
change is the 504-node `reference-core` plan SHA256.

The reader now selects the exact v96 catalog for its explicit v96 source
profile and retains the complete C2 catalog for its explicit v95 profile.
Unknown source profiles are refused. The current catalog is checked in full,
then its one declared reference-plan field is inverted and checked against the
complete original catalog. All original field/type checks remain mandatory.
The reader continues to use only the standard library, including when run with
`python -I -S -B` outside the checkout.

The normal `native_report` entry selects this current catalog. Its source and
profile identities, full sixty-phase receipts, all fourteen checks, nineteen
qualification families, 180-second qualification limit, three-second cleanup
limit, generation identities, archives and terminal custody remain unchanged.
No native source contract is replaced or manufactured by this component.

The source observer records a whole-file inverse for the independent reader.
Only two added catalog functions, explicit source-profile constants and one
normal-path selection call are added. Every other original byte is preserved.
The original catalog tests retain their complete classes, assertions and method
IDs. Their source comparisons use a clearly named historical data fixture;
the actual current reader and metadata are separately captured and reread.
Independent current-domain tests call the actual current reader.

The final bootstrap exporter already selects the current COMMON/operator
metadata through its existing complete successors. Its retained base exporter,
old metadata and catalog pins are unchanged by this repair. The native cold
admission gate already compares reports with the complete validated contract;
its implementation is unchanged as well.

## Authoring and source checks

Commit the complete source changes before first materializing the historical
reader fixture:

```sh
python -B -m tools.generate_hia_current_phase_catalog_successor --write
python -B -m tools.generate_hia_current_phase_catalog_successor
python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_current_phase_catalog_successor \
  tests.test_hia_cold_catalog_consumers
```

The author reads the exact declared historical Git blob, verifies its complete
pin, checks the current whole-file forward and reverse relation and writes only
the new historical data fixture. A different existing fixture cannot be
overwritten. The default check needs no historical Git fetch.

These controls are source and nonexecuting report-data observations. They do
not supply native compiler images or assert cold, installed, or whole-delivery
qualification. Matching-source native production and real cold replay remain
separate required gates.
