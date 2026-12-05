# Actual archive-verifier execution

The exact published `verify.py` completed successfully under `/usr/bin/python3 -I -S`, empty environment, in 7.097268343903124 seconds. Durable job `1a2475a30e3-e37d-10fba` exited 0 with complete durable output and no stderr. Every one of the 3,836 archived files and the original 168-method comparison was checked. Complete GitHub readback of all 66 binary parts and all eight original metadata/verifier files also matched their original bytes and Git blob IDs.

An earlier staging wrapper, job `1a2475944e3-e37d-10fab`, exited 1 before invoking the verifier. It compared complete stat objects, including atime, while reading a file. The corrected wrapper compares device, inode, mode, link count, size, mtime_ns and ctime_ns before and after the read. Both wrapper sources and the original failure are retained here; neither wrapper changes the product or its test outcomes.

The original evidence commit is `517c9d9ee2d0a863b924e284922cfbf46f441e56`; this additive receipt does not modify that commit or its archives. The native-install and cold-recovery qualification remains false.
