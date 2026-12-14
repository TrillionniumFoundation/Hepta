# PR1306 original keyword-module deadline failure

The original official native job **failed** at its unchanged 180-second keyword-module gate. Its cleanup completed within the original 3 seconds and observed ECHILD. The phase index records 32 completed phases, 6 pending phases, and 0 exceptions; the 32 completed reports pass. No complete nested qualification report exists. This capsule does not convert partial passes into whole-native qualification.

Source head: `208aaa493ddcb8f29aa8d2e64afe989eec9fd631`; tested PR checkout: `dc41ead22e19f9c4ac94d5951682acb5a13f33d4`; both use tree `15b647f548d944d1bbad03a3a0cfd61b76ffec28`. The keyword qualifier is byte-identical to base `1f42d962952a9ab76ac9d09be453d074e587b7fb`, Git blob `10ffd03f7558093ddff96ea4199fca2cf011fe25`. This identity alone does not establish the cause of the timeout.

The complete original GitHub artifact (ID 16727740419, 65,840,007 bytes) was downloaded once and every one of its 4,307 members was independently read and checked for CRC, size, and SHA-256. Its 405,321,792 uncompressed bytes were read without executing any supplied program. The included diagnostic ZIP preserves every original JSON/log/stdout/stderr member, including partial-stage records, plus the full original native job log and a complete member-hash index. Raw binary products and nested binary archives remain in the original artifact; they are not duplicated inside this smaller capsule.

The independent projections describe observed timing only. They do not identify environmental cause, prove a speed-up, change any qualification condition, or authorize a rerun. Original classic-cold and four delivery passes appear in the job log; they are separate gates and cannot substitute for the failed complete keyword-module matrix. Focused B07 55/55 evidence is separately published and likewise does not replace this failure.

No original job was restarted, no deadline or test count was changed, and PR1306 remains blocked pending a separately reviewed and qualified successor.
