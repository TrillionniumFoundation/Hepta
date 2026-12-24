# Explicit native v1–v7 CLI opcode catalog byte resources (separate profile)

This extends the independently qualified v8/v9 static data experiment
[#1580](https://github.com/TrillionniumFoundation/Hepta/pull/1580) with the
seven legacy schemas that the actual original reference CLI accepts. The
existing v8/v9 experiment and its proof/pins are not changed, rerun or treated
as proving any new version. Exact original reference `catalog --schema`
output and independent `opcode_catalog` + `output_json` pretty serialization
agree, including UTF-8 and trailing newline. The profile's explicit pinned
original catalog lengths and SHA256 values are in `pins.json`; unlike v8/v9,
these are pinned actual original CLI data, not claimed as checked-in catalog
documents. The unchanged bounded resource author writes 21 distinct slices
(three per schema, <=8192 bytes each) with its own data-specific module names.

The independent checker admits each complete source Core and proves the
per-slice partition of all u64 indices, exact word literals, lengths, zero
padding and invalid interval result. Four admitted-but-mutated Core cases
(word, invalid return, length, dispatch pivot) are refused. Optimized Python
refuses before any action. The actual original CLI default resolves to the
exact v9 identity; v0/v10, shorthand v9 and empty schema refuse with exit 2
and no stdout, and direct `opcode_catalog` rejects the same inputs. No new
schema or admission capability is granted.

The 21 slices represent 144,330 actual CLI bytes and 18,045 valid u64 words
(30 zero padding bytes). Every successful native replay must verify all
of those words plus 42 byte-length/word-count and 105 explicit full-width
out-of-range calls. No old source proof or native evidence transfers.
The true source proof remains distinct from all-input machine ISA refinement.

## Original admitted compiler and explicit native data only

Actual B3 admission is scoped to original exact #1547 commit
`602a667de5125103ae3155b8437ac2fd89a03887`, tree
`962612386ae81e0de91d56c3e659bf860b413adc`, using original
`admit_cold_build` and actual prior matching PASS SHA
`6d7ecdaa8dbe6bc479d1320fc8d74d4ffaf78e2273bed9b15585ca43762638d7`.
The actual compiler SHA is
`b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96`.
Later same-source cold repeat failed (SHA
`17541af6edcca651ec7bf91017a94aaf48bcdf52fc2a5cd4e943e00ae65b0bba`)
and remains failed. Neither this profile nor #1580 is a new cold admission.
No old source/descriptor pin is rewritten. The data experiment uses original
v8 scalar Core for all versions' catalog payloads.

Run `author.py --source-root <exact-parent> --check` and
`check_shape.py <exact-parent>`, then `test_shape_controls.py <exact-parent>`.
Run `qualify.py build --source-root <exact-parent> --compiler <actual B3>
--cold <exact passing report> --repeat-failed-cold <exact failed repeat>
--output <new private output>` under the original separate 180+3 process
owner; each native observer separately owns its unchanged 20+3 budget.
The driver emits every ELF object twice directly using B3, verifies
transactional short output, links original ELF only, compares exact linked
and live RX/sealed inode and actual readback. A separate experimental source
profile does not activate default CLI, service, MCP/install, production or
grant admission authority. See evidence for actual executed results.
