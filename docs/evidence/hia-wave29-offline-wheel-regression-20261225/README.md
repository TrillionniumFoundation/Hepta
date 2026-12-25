# Wave29 exact offline developer package regression

Exact current Wave29 parent #2211 `c5b005060038ffee5503e8b30ebdc5840d5f575e` (tree `272c56120272e2e9742ce48c764408702ad2db3e`). Separate tested source-only commit `6e3ca697063cba3a9638cd64d5aefc2a85200a1f`, tree `534745ef99d07bcdd06734fc7d2edb51c8d02126` equals the staged local tree. All ten changed source files were compared byte-for-byte at the immutable remote commit.

Carry the exact four previously reviewed developer-only package checker/test files from #2191's source commit `2c48657d4766156270161f23c301bda3a91a3bf9` plus four matching-base documentation replacements (onboarding README, assembly guide, seven-owner and canonical archive documentation). Add their four literal developer manifest entries. All newly introduced Wave29 native author/API source files remain unchanged. The original generated support writer/check passed with 5,522 pins; only two automatically inventoried developer checker paths and five expected docs/manifest identity hashes changed. All nonidentity support semantics remain equal. All 38 static packaging fixture tests passed (27 wheel, 11 sdist).

## Fresh actual normal package build and independent offline readback

CPython 3.12.16 and setuptools 84.2.1 normal PEP 517 backend; actual candidate sdist 39,446,027 bytes, 3,478 regular members, **2,416/2,416 declared source members exact**, no missing/mismatched. The second wheel was built from this own checked archive's extracted source, not an alternate historical archive.

| Item | Direct wheel | Own sdist-derived wheel |
| --- | ---: | ---: |
| ZIP bytes | 7,393,454 | 7,393,454 |
| Regular payload files | 655 | 655 |
| Payload bytes | 35,866,156 | 35,866,156 |
| RECORD rows / hashed rows | 655 / 654 | 655 / 654 |
| Independent exact payload comparison | 655 / 655 | 655 / 655 |

The whole ZIP fingerprints differ, while every individual file byte, complete raw RECORD and payload identity match exactly. Independent offline readback verified all 655 file pairs and 650 exact checkout-bound package entries, including 205 Agent resources and 31 direct package data paths. Developer checker/test files remain absent from the two wheels. Complete raw RECORD and compressed per-member SHA/size/checkout binding receipt are retained alongside REPORT.json. The large archives themselves are not committed.

No native author, source execution, installation, wheel code import/execute, runtime, admission, owner/effect/loan, mapping, verification, production, default or current cold gate is changed or claimed by this package-only result. Earlier #2211 scoped 34 actual groups and #2214 distinct complete full source-support archive remain historical; the latter is not a bounded pip sdist and does not qualify this changed source identity. Full current-source author maintenance refresh remains separate.
