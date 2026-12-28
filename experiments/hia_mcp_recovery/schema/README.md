# Concurrent AgentStore schema initialization

The [ext4](sandbox-ext4.json) and [tmpfs](ai395-tmpfs.json) runs each observed
12,960 concurrent opens with the revised [store](../../../hepta/hia_agent_store.py).
Four workers ran 300 rounds and eight workers ran 120 rounds in each
of two pools. The first pool used threads and the other spawned processes.

Each round opens a fresh database, then reads a committed request during
an uncommitted write. After rollback the owner removes two tables in this
disposable database. Simultaneous openers must restore both tables without
changing the request. Every participant checks the database identity,
WAL mode, 10-second busy timeout, table count and committed request.
Each round concludes with SQLite's integrity check. These results cover
successful runs on these filesystems. Longer write delays can exceed
the timeout. Earlier schema contention is recorded in [CURRENT](../../../docs/CURRENT.md).

To replay the evidence, run `python3 -IB experiments/hia_mcp_recovery/schema/audit.py`.
To repeat the measurements, stage the harness beside an isolated copy
of the package. Set TMPDIR to a private directory on the target filesystem.

~~~sh
set -eu
stage=$(mktemp -d)
cp -R hepta "$stage/"
cp experiments/hia_mcp_recovery/schema/stress.py "$stage/"
python3 -IB "$stage/stress.py" 300 4
python3 -IB "$stage/stress.py" 120 8
~~~
