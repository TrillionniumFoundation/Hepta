# Service, controller and continuation builds with the recovered CLI

Both builds took their seed from the **second restored compiler** of the
[keyword recovery experiment](../README.md). The exact 628,650 bytes
matched the reviewed compiler before either build. These are independent
private Linux x86-64 trials on different source revisions.

## Service and controller on 6155da3

The [combined driver](../../hia_direct_controller/combined.sh) ran on
[6155da3](https://github.com/TrillionniumFoundation/Hepta/commit/6155da30cda87d594c3514f03853b233ad3e26be).
It installed the service and rolled back, built and installed the controller,
then used the installed service's own installer in a second empty store.
All 20 installed files and the three 7,040,461-byte package streams agreed.
The [trace](census-6155da3.json) counted 1,096 HIA and 3,199 shell and
utility execution attempts. The traced build made zero connection attempts.

The separate installed tests exercised 58 stateful and 26 stdio cases,
681 calls, 362 schema cases and seven local service launches.
The [installer report](install-6155da3.json) accounted for 87 execution
records and 36 refusals with no published entries. These checks apply to
the private controller and service. They leave remote Worker admission
and active installations outside the trial.

## Continuation builds on 38c94fa

The original [continuation suite](../../hia_native_continuation_build/README.md)
ran on [38c94fa](https://github.com/TrillionniumFoundation/Hepta/commit/38c94faeeaa293b72e7c5b413e110257bb8f0e66).
The [receipt](continuation-38c94fa.json) records six transport images,
548 sealed HIA children, 61 native stream calls, six packer guards,
284 command cases and 71 refusal checks. Its 87 regression and 39 consumer
tests passed. Two separate wheel replays also passed. The host still
checks and publishes files.

## Reproduction

Use the original [controlled service replay](../../hia_direct_controller/README.md)
and [continuation run](../../hia_native_continuation_build/run.sh) with the
two clean source checkouts above. Set SEED to the absolute path of the
second run's `recovered` executable. For the service trace, link the
source directory to WORK/source before invoking the trace checker.
Run `python3 -ISB verify.py` in this directory to compare the public
records with the original controller and continuation fixtures.
