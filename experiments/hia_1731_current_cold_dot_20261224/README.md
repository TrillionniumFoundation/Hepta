# Exact #1731 current source cold: original-budget timeout retained

Original fresh source-only replay of clean #1731
`cd47ce81895b6e7c876fe40bf0514b3b7cf132b4` tree
`1873494dd40e236303cd394cc91803357ddf4e75` failed the unchanged original
180-second qualification boundary. Outer 6/11 checks; owner timeout, exit
-9, observed ECHILD, wall 180.923295977 seconds including cleanup. 34 of 38
phase receipts completed (4,310 phase checks), 0 phase exceptions; the
unfinished four phases and missing complete nested report were not qualified.
The genuine earlier exact #1702 pass (166.800423027 s) is retained separately.

Independent readback of the actual #1731 failure: all 4,390 original/source
export members match, all six generated generation image bytes equal the
corresponding actual #1702 images; all 34 completed phase report and packed
archive hashes match their own raw receipts. Compared with the earlier
successful #1702 run, all 34 completed phase check maps agree and all 1,738
matched native-observation identity tuples (case, input/output bytes/hashes,
ABI status, result and source) agree. Summed wall for those workers increased
215.828328159 to 257.273342761 seconds; matched native elapsed increased
46.551165314 to 53.539193243 seconds. These overlapping phase times are not
end-to-end runtime. Most of the largest differences were names and signed
phases. The source set and host/time differ; identical work on completed
phases is not a causal attribution or proof of repeatability. No budget
change, unexecuted gate waiver, late report acceptance or default/installed
qualification. No repeated unchanged timeout campaign was launched.
