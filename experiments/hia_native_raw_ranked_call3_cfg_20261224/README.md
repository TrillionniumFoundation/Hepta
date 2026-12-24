# Explicit raw HIA ranked three-function graph, native packet and A64 words

Distinct extension of the preceding two-function raw source scope. This
explicit canonical v1/v2 source profile has a sole exported first function and
two internal pure u64 functions, each with one two-parameter block. The entry
calls the middle function, then calls the leaf with an available local pair
(including the first call's returned result); the middle calls the leaf;
each executes one selected wrapping add/sub/mul and returns an available u64.
The prescribed call graph has exact ranks [2,1,0] and ordered call sites.
All names are variable exact ASCII identifiers of 1–128 bytes, whole raw cap
8192, exact canonical string-valued JSON function attribute. Distinct
per-function name scope allows identical local names across functions. No
general graph discovery, arbitrary branch shape, recursion, effects, v2 star
or expanded syntax; outside-profile ordinary-valid forms may refuse.

Actual native HIA DFA/lexical/event and exact nonhash name folds determine
raw identifiers, their intervals, the selected arithmetic opcode and all call
target/operand references. Native bounded descriptors validate the prescribed
graph, graph-specific ranks/argc, available typed slots and ordered call
arguments. Native packet projection generates all 160 HCFG6402 words;
independent original ordinary Core admission and packet serialization check
the actual packet bytes, not used as the actual packet producer. The unchanged
native authored HCFG6402 lowerer emits each actual 864-byte A64 text body
under its same output/workspace and canary contract. Actual stock x64-host
native object/linked text and closed abort import/relocation identities,
all live text before/after checked. No B3 or installed/default claim.

Actual first source run passed the unchanged 20+3 owned budget.
9 native original-verified descriptors, 333 map intervals including canonical
JSON function-reference content, 513 ordinary Core VM cases, 17 native
lowerer calls (9 accepts and 8 no-write controls). Full raw, semantic,
rank/target and malformed-state controls retained. Exact source SHA256
07f54fd37747e2201789a13837c4afebb7f58a8c44bc91759618c83ed7533c28,
unchanged original lowerer
423eb84dee2cfeb2e1c8bf1cdf8cfef736de9d1b3195c9bbc3df95db427a6ee4.
Historical original source commit 5eeb378bf008d70921eef9cae3702146a9a755a6
and tree ac8903994ea8e0fb5646b56dea26416c9cecf88b; addition has not acquired
whole-tree cold/installed admission. Actual source report SHA256
4d79830124a05575da7092c6a41ddf5c2c4a139590a332746a1d097a5abbb75d.

Separate nonexecuting supplied-machine proof decodes complete actual word
paths, exact 80-byte frame, saved/restored LR, private slots, ordered BL
site and target rank, poisoned volatile registers across calls, ARG0/ARG1,
all returns and padding. Pinned Z3 4.13.3.0 under original 5000ms timeout
resolved all 81 bit-vector obligations UNSAT: per case six ordered call
argument and three return refinements. Nested callees are evaluated via
their independently proved actual closed word semantics, on the actual
caller arguments. Three nonexecuting mutants: self BL and wrong ordered
BL target refused; wrong leaf arithmetic SAT. All nine full actual native
text bodies exactly match independent original mnemonic assembly, without
relocations. Independent proof does not substitute for execution.

No QEMU/guest launch, no retry or workaround for the separate earlier
3.5 GiB A64 target preflight refusal. No target ABI/physical claim, no
general termination claim, no production/default change. Caller-relayed
source state and scope remain unauthenticated, no authority transfer.

Reproduce with exact original source and prior frontend:

    python3.12 -I -S -B author.py --source-root <exact-1702> --prior <exact-1778-front.hepta> --check
    python3.12 -I -S -B qualify.py --source-root <exact-1702> --output <fresh-source-run>
    python3.12 -I -S -B static_proof.py --source-root <exact-1702> --receipt <source-run/report.json> --receipt-sha256 <exact-sha> --tool-root <pinned-tool-root> --output <fresh-static>
