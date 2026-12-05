# Native package failure diagnostics across temporary wheel cleanup

## Product change and remaining native build issue

Source commit **82739ca1c0cd812801cc02066d1c4a3971043082** is a sole child of the actual D4 distribution commit **e730a4679dadbeacb78f6f651295a9bcc801d74a**. It changes only:

- tools/hia_native_package_imports.py: carry the original nonzero child return code and bounded original stdout/stderr snapshots in the exception.
- tests/test_hia_native_package_failure_diagnostics.py: seven real subprocess/filesystem controls.
- .github/workflows/hia-core.yml: add this one module to the existing complete source-control suite. All existing workflow deadlines and clean-result conditions remain.

The old run_clean_build exception named a component.source-entry directory as retained, while the ordinary wheel backend owned the enclosing TemporaryDirectory. On failure that outer context deleted the named logs. The new exception carries a versioned JSON diagnostic, so the original failure can be inspected after cleanup. It does not make a failing native build successful.

Each successfully observed stream snapshot carries its full byte length and SHA256. At most 32 KiB of original bytes per stream are represented as reversible base64: the whole snapshot when small, otherwise exact first/last ranges with offsets and complete=false. Missing, redirected, changed or oversized files are marked unavailable. No full digest is invented for unavailable data.

The failure-only reader never reads more than the initial file size, at most the existing 64 MiB input bound. A changed file is refused after bounded reading. Ordinary diagnostic exceptions retain the original child return code; KeyboardInterrupt and SystemExit still propagate. These are file-snapshot observations, not a claim that arbitrary descendants have terminated. The original successful construction, source custody and product checks are unchanged.

## Actual original failure

Original Hepta run **47453318091**, native job **145460377429**, source **5c3497f569949bc6ff2043a3bb0f25a5b00f226e**, reached the real installed div/rem factory test. That test failed inside the captured native package source entry. Its outer log named /tmp/hia-wheel-aqj19cef/release/component.source-entry, without retaining the inner stderr in the exception.

The complete original job log is included. The two exact original artifacts were independently re-read after a local environment replacement:

| Artifact | Compressed bytes | Members | Expanded bytes | Relevant result |
| --- | ---: | ---: | ---: | --- |
| 15906291126 | 1,683,654 | 70 | 14,141,457 | No source-entry files or matching payload |
| 15904433360 | 450,140 | 239 | 8,887,051 | Complete 7,727-byte outer div/rem error log; no source-entry files |

All 309 original members were read completely and checked against CRC and whole SHA256. The relevant original div/rem log is included separately. The signed download URLs were not published. The old inner native failure cause remains unobserved; it is not inferred from these missing files. This work closes loss of failure diagnostics, while the real wheel must still be qualified in the common package.

## Actual controls, with unchanged process owner

Both desktop operations used the exact original process-owner source 6f600ab75894859b9840c0311cc8891a67b6c53a, with a 30-second control interval and the unchanged maximum 3-second cleanup. No native build, Git command, model turn or maintenance study cell ran.

| Original job | Scope | Actual result | Whole wrapper time | Cleanup |
| --- | --- | --- | ---: | ---: |
| 1a2446ba65d-e37d-d5e3 | Original source versus first diagnostic revision | Old 1 FAIL; first revision 5 PASS | 1.000827927 s | 0.152947210 s |
| 1a2447306a1-e37d-d6b8 | Two independent review findings, then final revision | First revision 2 FAIL; final revision 7 PASS | 1.277843203 s | 0.136707102 s |

Both durable operations ended succeeded/exit0 with full EOF and no timeout. Both owners observed ECHILD, reaped the leader and reported no remaining direct children. Full original owner requests, receipts, test logs, results and exact input sources are retained here. The first operation's success applies only to its original five controls; the two later review findings remain visible in the next operation.

The two review regressions are concrete:

1. During a real descriptor read, the control appends 32,768 bytes to an initially 16-byte log. The first revision actually read 32,784 bytes before rejecting the changed file. The final revision requested and read exactly 16 bytes, then rejected the changed snapshot.
2. A real child replaces its stderr pathname with a self-referential symlink before exiting 37. The first revision allowed the path-resolution RuntimeError to obscure the original status. The final revision preserves returncode 37 and reports the diagnostic stream unavailable.

The final seven controls also cover reversible binary bytes after outer directory cleanup, bounded exact ends of larger logs, initially oversized files, redirected paths and unchanged successful product return. The successful fixture product is explicitly not a native wheel qualification.

Independent source reviews are included. They verify complete inverse relations back to the original source, preservation of the original successful path and old _physical helper, and the final hard read bound.

## Source and evidence custody

The source commit's complete original and candidate Git trees were independently hashed: 337 tree objects each, 8,884 unchanged old leaves, exactly the three intended changed/added leaves. The original commit object was reconstructed byte for byte, including its -0500 timestamps and absence of an added trailing newline.

A local execution environment was replaced during this work. All final production sources and both actual remote controls had durable Git/remote originals; no test outcome was invented from vanished files. The immutable baseline ZIP re-read is explicitly a new read-only observation, not a replay of the historical build.

Transient SSH read errors are retained. Each continuation used the same original job or exact file version and offset. No failed read caused a new business execution.

The source commit is already an ancestor of the A5 normal archive-author candidate. This evidence checkpoint does not change that candidate or grant any fresh cold, installed MCP, ELF, rollback or recovery qualification.
