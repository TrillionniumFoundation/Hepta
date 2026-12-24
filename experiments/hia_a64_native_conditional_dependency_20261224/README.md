# Native HIA AArch64 bounded conditional graph dependency optimization

Same 373 exact ordinary four-u64 source graphs as the independent #1690 candidate. Native HIA validates all original fields, backward marks total result-reachable arithmetic and all four operands of live comparison/select, emits live words only and selects X0 directly for final active result. Separate source only; unchanged original direct code planner, typed Core validation, no new generic branch/ordinary ABI.

4,239 actual native x64 word planner queries and same4,239 actual A64 guest planner calls;1,323 invalid descriptors;373 actual complete supplied-machine condition/word all-input UNSAT;72 signed/unsigned actual machine mutants SAT not executed;21,261 real generated AArch64 guest ABI calls/full loaded bytes. Native text6,736→3,388 (49.7% smaller), all373 smaller. Four separate closed bounded modules under original six host and guest caps; no physical timing, default/installed/general qualification.
