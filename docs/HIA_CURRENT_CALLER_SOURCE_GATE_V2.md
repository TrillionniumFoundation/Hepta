# Current and retained caller source gate v2

This new gate consumes the merged current caller v3 domain without modifying the original gate or its history. It preserves the original 183-control plan exactly: 117 retained controls execute in their complete 470e136d4d348bc0a217f44fe81cf6f624f4e904 source tree; 66 current controls execute against the actual merged source. The 117 retained method bodies must remain exactly equal in the current source and the pinned historical tree.

Author with `python tools/generate_hia_current_caller_source_gate_v2.py --source-base COMMIT --write` after the v3 current caller profile has been sealed and committed. The author requires complete committed current bytes and modes, preserves the original plan/partition, and records exact inverse/forward source relations. Its pending profile and archive are explicitly unqualified and cannot be executed.

Run `python tools/hia_current_caller_source_gate_v2.py --source-profile native-main1941-stage46 --report REPORT` for source admission and the two declared control groups. It retains actual source custody, requires unfiltered original test inventory, and does not transfer any native, cold, installed or deployment qualification.
