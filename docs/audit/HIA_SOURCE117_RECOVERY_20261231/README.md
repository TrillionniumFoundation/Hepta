# Fixed source117 recovery on a hosted runner

This is one bounded source-only replay of the previously reconstructed integration
between `4674035adabe4377de6556ba0cd76153fc16a6b5` and
`9a26894ff9da20a9da97e616205b28c9f58c65ad`, with the exact reviewed
main116 resolution, complete inventory addition, and retained-prefix AST fix.
The source input reproduces the seven final file pins from the local run.

The latest local attempt (session 3553) failed: author-write returned -9 after
84.40918225500081 seconds, before the original 900-second deadline. The observed
terminal record is preserved in `previous-attempt-observation.json`. It is not
a reconstructed raw owner receipt. There is no kernel evidence establishing the
cause, so this controller makes no OOM diagnosis. The local executor subsequently
returned 502 and the H tunnel returned 404/tunnel_client_not_seen.

## Exact execution scope

The controller uses ordinary Git fetch, the original parent and merge-base checks,
and a real no-commit merge with exactly the original four conflicts. It verifies
the automatic source postimages, resolves from the complete reviewed inputs, and
applies the unchanged 21,000-byte inventory patch and 3,657-byte AST patch.
The three generated-document conflict seeds are temporary inputs only. Every
original author must run before they can become accepted generated output.

All 117 author stages run in both write and check mode. The original complete
11-module source gate then runs. Each of these three phases retains its original
900-second limit and 3-second cleanup allowance. No test, generated HIA author,
legacy source digest, skip rule, or native acceptance criterion is changed.
The original CPU-1 affinity and Python 3.14.10 are retained. The controller adds
read-only memory and cgroup observations to make any new termination observable.

The three runner scripts are exact inverses of the previously executed local
scripts after the explicitly recorded path substitutions and hosted-run metadata
correction in `controller-path-substitutions.json`. The author inputs themselves
are byte-pinned in `inputs.json` and checked again by the original reconstruction
script. Worktree creation, dependency installation, and diagnostic capture are
outside the original source-phase budgets.

A successful result means SOURCE_ONLY_PASS for this fixed 117-stage source
integration. It is not qualification of the controller commit, the later c313
readmission fix, checked-shift 118-stage registration, native compilation,
installed Worker, solver obligations, final release, or the full HIA rewrite.
The previously unknown local and H jobs keep their UNKNOWN state; this controller
does not cancel, relaunch, or reconcile those task identities.

## Evidence and next integration

The workflow uploads the original merge records, all author/gate output, source
receipts, a full Git delta, controller outcome, and resource observations on both
success and failure. It does not publish an accepted source ref or replace a raw
historical failure. A queued workflow is not an execution result.

After a real pass, the resulting source delta can be reviewed in the ordinary
integration chain with the separately tested current-MCP fix, checked-shift and
parity frontiers. The 118-stage union and its actual native/install gates must
still pass before main or legacy retirement can be completed.
