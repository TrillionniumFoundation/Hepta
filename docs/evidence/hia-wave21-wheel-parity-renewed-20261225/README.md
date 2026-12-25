# New actual offline developer wheel payload parity

The prior #2190 local source was lost when the Dot computer was reprovisioned. This is a newly implemented and independently tested developer-only checker, not recovered or reconstructed prior bytes. Exact current #2177 base `9f31750c53fe47d89415ac98bb470ce2f7fc92d3`; separately published source-only commit `2c48657d4766156270161f23c301bda3a91a3bf9`, tree `2fb7565b673f574cbb2fc76224f445eb452f2164` equals the local staged tree. All nine changed source paths are checked byte-for-byte at the remote immutable commit.

27 fresh wheel diagnostic fixtures and 11 original source-archive regression tests passed together (38/38). The original source support writer/check both passed on 5,498 pins; only the new automatically inventoried checker and original three updated identity hashes differ. Nonidentity support semantics equal. Exact previously verified #2189 README and #2184 qualification docs were composed on matching/absent prior paths; no new Wave21 API or runtime change.

## Fresh normal build and independent byte readback

CPython 3.12.16, setuptools 84.2.1 ordinary PEP 517 backend. Fresh actual candidate sdist: 39,378,623 bytes, 3,454 regular files, 2,392/2,392 exact declared membership, no missing/mismatches. Its own verified extraction supplies the second normal wheel source build; no external payload or historical archive is substituted. No wheel installation, imports or execution.

| Item | Direct source wheel | Own sdist-derived wheel |
| --- | ---: | ---: |
| Wheel archive bytes | 7,338,863 | 7,338,863 |
| Actual regular member count | 646 | 646 |
| Actual payload bytes | 35,648,547 | 35,648,547 |
| RECORD rows / hashed rows | 646 / 645 | 646 / 645 |
| Independent member payload parity | 646 / 646 exact | 646 / 646 exact |

The whole ZIP fingerprints differ, but all regular member bytes, identical raw RECORD and payload fingerprints match. The original read-only source archive checker and newly written wheel checker both succeed. Separate offline byte-by-byte readback independently validated both complete member rosters/RECORDs and 641 exact checkout-bound package files, including all 205 original Agent resources and 29 directly declared package-data paths. Developer-only checker/test paths remain absent from both wheel payloads. Nothing was installed or imported.

Complete raw RECORD and compressed per-member exact SHA/size/source binding receipt are retained alongside REPORT.json. No large archives are committed and no native, runtime, security, admission, owner/effect/loan, mapping, install, production/default or current cold gate changes/claims. Full current source author refresh remains a separate source maintenance qualification, not claimed by this package receipt.
