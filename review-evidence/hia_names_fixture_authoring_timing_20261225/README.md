# Actual exclusive names fixture-authoring timing: retain baseline

This is the preregistered timing follow-up to #2028. Two detached matched source projections contained exactly 5,442 original closure members (106,233,727 raw bytes each before the candidate source edit). The original map independently matched every member of the exact #2029 failed-retry cold report (receipt SHA-256 `1a237f4f8d929e5b85aa3fd290cf9a09eddaec782609fcf35295ea65d76db4e5`). Source manifest digest `5f98bd3fe27d89faa2e95657cc48bd9dc709b3a9996d0ff528ab15dfe491366a`. Candidate separately regenerated the original source-support contract and independently validated manifest digest `83c1c04939255da9964dd93299dab95bf20272791913f9c0245ada1484021bb8`. The exact file set was unchanged; only three proposed fixture-authoring source files and their derived support document differ. The candidate is not cold-admitted.

## Exact current-source correctness before timing

Four actual original `produce(names, profile)` calls, separately instrumented for correctness only, retained original full before/after source verification. Original/candidate classic assembly calls150 (111 accepted,39 rejected); keyword164 (125 accepted,39 rejected); both retain 106 root /402 total actual VM invokes and all40 refusal records, exact traversal/assembly trace hashes and reference bodies. Pure cases authoring2→1, syntax value author calls38→20. Classic reference SHA-256 `9281867094737334c7b5d41e02cfcf90b4af2fcf9f9e9b6b253d31397ce82e33`; keyword normalized SHA-256 `506160b980b2db531ebcef9480283e7cb94918aa10f5d3477dc5ddc4dc683a26`, removing only the original `component_reference.started_ns` and `component_reference.completed_ns`. No timing score from these instruments.

## Actual uninstrumented fresh worker timing

Original fresh worker command `python -I -S -B tools/hia_selfhost_references.py --family names --output ...` and original optional keyword profile. One independently owned fresh worker at a time, no change to original verifier, deadline, supervisor worker cap, native path, default, authority or result reuse. Sequence per profile ABBA then held-out BAAB (`A` original, `B` candidate), separately measured process user+system CPU and wall, 16 unique actual workers. Every actual original worker passed its own before/after full source snapshot checks and all semantic reference payloads were exact within profile after the two documented keyword timing fields only. Raw reports and original source maps retained.

Preregistered decision: >5% median paired CPU gain, both held-out CPU pair wins, and no >5% median wall regression, for each profile; otherwise retain baseline. Pair-level CPU gain and wall regression are in `timing-report.json`.

| Profile | Median paired CPU gain | Median wall regression | Held-out CPU wins | Pass |
|---|---:|---:|---:|---|
| classic | +3.415465% | -3.922452% | 1/2 | No |
| keyword-modules-v1 | -4.448526% | +4.342452% | 1/2 | No |

Classic held-out CPU gain -1.678647%, +3.723255%; keyword -2.372379%, +0.205040%. Both fail the predeclared CPU criteria. Do not pool profiles, promote fixture-authoring candidate, or claim closure of the original global cold deadline. The original baseline remains unchanged; #2029 original cold retry remained failed independently. No full cold was attempted here, no native execution or runtime dispatch change.

`raw-evidence.tar.zst` losslessly retains all actual worker reports, per-attempt command/process timing receipts, current correctness reports, source manifests and experiment scripts. 82 raw files, 64,175,708 raw bytes, archive 1,480,985 bytes SHA-256 `53b6a27060934c4256292399eafc074c9ec7d4b4d6d2099af91fa28122bd835d`. Independent streaming decompression verified every member's exact raw SHA-256 and size against `archive-members.json`. Independent uncompressed readback verified all16 raw report hashes, full reference payload equality, and recomputed the unchanged decision.
