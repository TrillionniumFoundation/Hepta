# Independent original D9d failed-artifact readback

This isolated five-file tree reads the exact official artifacts for original Formal run 47042018320, Verified run 47042018260 and Core run 47042018253 at D9dced38eee480f073d9692d9c09424292e5a52c1. The original native jobs failed and remain failed. Core's overall workflow may still be running; its fixed native job must be terminal failure.

Each matrix case has its own 300-second complete observation deadline, plus at most 3 seconds for forced process cleanup, inside a 10-minute CI job envelope. Metadata, download, complete ZIP size/SHA256, every member CRC/SHA256, complete physical phase journal/plan export and complete source/output readback must finish within the observation deadline. The original 180-second cold work and 3-second cleanup budgets are not changed.

The API token is sent only to api.github.com. Artifact redirects are followed without that token. Signed URLs are never written to source, logs or exported artifacts. Every original artifact member is read even when it is not selected for export. Exports contain complete selected reports and raw original phase journals/plans, with an exact full-member index. No original compiler, image, cold workflow or installation is executed or retried. A transport readback success gives no native or whole-cold qualification.

The original ROG Formal URL-expiration failure and 300-second partial-download timeout remain separate evidence. This workflow is a new read-only observation on a different host; it does not rename those attempts as successful.
