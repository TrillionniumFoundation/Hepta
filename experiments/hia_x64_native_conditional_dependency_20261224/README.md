# Native HIA whole finite conditional DAG dependency and liveness

Separate #1689 source with exactly the same 373 ordinary verified Core graphs (four raw-u64 inputs, 1–3 pure arithmetic or explicit signed/unsigned compare+select). Native HIA checks all original descriptor fields, backwards marks result-reachable total expressions, computes condition-aware live operand use (including both compare operands and both candidate values), reuses dead register for pure arithmetic or false-result register where valid, and emits actual register machine bytes. All previous source profiles and original caps unchanged.

Actual 6,014 native queries,1,323 invalid descriptors,373 machine all-input refinement UNSAT,72 signedness semantic mutants SAT not executed,21,261 actual generated complete ABI checks/full output digest identical to #1689. Text6,396→2,622B (59.0% smaller);263 smaller,0 larger. Four independently linked closed <=96-symbol modules under original mapping limits. 

Matched GCC14.2/Rust1.95 -O3 actual 48 cases,258,048,000 timed calls,1,008 paired blocks. Median case speed ratio0.999784 vs #1689, latency ratio1.000104 C++/0.999572 Rust; mixed 23/48 and30/48 wins, near parity not universal performance. Exact raw CSV rows compressed losslessly, hashes and source/linked reference identities retained. No default/production/general ABI claim.
