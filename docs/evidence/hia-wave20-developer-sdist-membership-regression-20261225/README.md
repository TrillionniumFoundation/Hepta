# Wave20 bounded developer source distribution membership regression

Actual source-only parent: #2167 `a0461b5f90999f3dc099ed8d4efad76ce83915c3`, tree `7420f4d8431f7f9761281392649e7f56db6f956e`.
Exact separately published source-only candidate: `7d4a6837dc83d3d9e4ad8f37d6c2fa38acb3ee23`, tree `e75555ddeed27caecc3ed35147052c9b246adba8`. Six source paths verified byte-for-byte via immutable remote readback.

The Wave20 source distribution carried the bounded seven-owner/canonical developer tools but lacked the existing declared-MANIFEST membership checker and its regression suite. Copy the exact #2140 checker and its original eleven tests, unchanged; explicitly include both in MANIFEST.in. Add the omitted developer archive-check procedure and a canonical route cross-reference. The original generated support writer/check were run; source membership automatically added only the checker path. Non-identity support semantics remain exactly unchanged. The checker and tests are developer-only artifacts; no production package configuration, ordinary admission, default, native helper, owner/effect/loan, mapping, installation or security gate is modified.

Actual CPython 3.12.16 / setuptools 84.2.1 ordinary PEP 517 backend source archives:

| | Original #2167 rebuilt | New exact source |
| --- | ---: | ---: |
| Regular archive members | 3,429 | 3,431 |
| Exact declared members | 2,367 / 2,367 | 2,369 / 2,369 |
| Missing / mismatched | 0 / 0 | 0 / 0 |
| Original support members | 5,475 | 5,476 |

Exact regular archive delta: the two approved checker/test files added, none removed; 3,424 unchanged. Only the four changed source/manifest/docs files and generated packaging SOURCES.txt changed. All eleven original packaging tests passed. Original source contract check passed on baseline and candidate. Raw gzip archive hashes are independent fresh build observations; timestamps are not claimed reproducible across earlier archives.

No extraction or execution of archive code by the membership checker. No native author, benchmark, installation, full derived refresh, current cold, runtime, production or other qualification is inherited or executed in this receipt. The source membership check does not replace the original complete source validator or the developer/native qualification routes.

See REPORT.json for exact source, archive, support and original checker/test identities. Only concise evidence is committed, not the large source distributions.
