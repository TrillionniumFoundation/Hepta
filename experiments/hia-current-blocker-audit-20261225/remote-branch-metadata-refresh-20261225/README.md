# Refresh: branch metadata only
This is an additive read-only metadata census, not source/branch retirement acceptance. No branch content or patch was inspected, tested, merged, or deleted.

The authorized GitHub GET sequence returned 1,593 unique branch names and 1,591 unique head commits, with two duplicate-head groups. Sixteen pages consisted of 15 pages of 100 and a final page of 93. Page 10 initially returned no usable structured JSON; its one successful retry is recorded. This is a non-atomic paginated observation, not the total at publication time. The individual main branch metadata GET agreed with the captured main head efc25976cddc127aca6ec763aea404a723adc7e1. The later #2333 draft branch dot/docs-current-anchors-20261225-efc25976 was not present in the captured list; do not infer the live total from this refresh.

Relative to the previous preserved census: 60 newly observed names, zero absent names, four changed branch records. Same head SHA identifies a duplicate ref snapshot only, not patch equivalence, ancestry/merge eligibility, closure or authority to retire.

The compact inventory decompresses to the exact local normalized inventory; the ordered page archive decompresses to all sixteen exact normalized page receipts (offset/size/hash in manifest), preserving the original response metadata rather than branch contents. Previous snapshot immutable. Eventual cleanup remains HOLD until full acceptance and a distinct reachability, content and merge review.
