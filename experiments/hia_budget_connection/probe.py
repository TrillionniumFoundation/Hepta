"""Exercise a real blocked writer and a closure probe without executing any extra SQL."""
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic_ns


def main(probe):
    with TemporaryDirectory() as d, ThreadPoolExecutor(max_workers=2) as pool:
        path = Path(d) / 'database.sqlite'
        ordinary = sqlite3.connect(path, isolation_level=None, timeout=10, check_same_thread=False)
        ordinary.execute('PRAGMA journal_mode=WAL')
        ordinary.execute('CREATE TABLE t (id INTEGER PRIMARY KEY)')
        private = sqlite3.connect(path, isolation_level=None, timeout=10, check_same_thread=False)
        attempted = Event()

        def insert():
            attempted.set()
            ordinary.execute('INSERT INTO t VALUES (1)')

        def check():
            if probe == 'cursor':
                ordinary.cursor().close()
            elif probe == 'legacy':
                ordinary.in_transaction
            else:
                raise ValueError(probe)

        try:
            private.execute('BEGIN IMMEDIATE')
            writer = pool.submit(insert)
            assert attempted.wait(5)
            try:
                writer.result(timeout=0.1)
            except FutureTimeout:
                pass
            else:
                raise AssertionError('early ordinary writer')
            start = monotonic_ns()
            future = pool.submit(check)
            try:
                future.result(timeout=5)
                blocked = False
            except FutureTimeout:
                blocked = True
            elapsed = monotonic_ns() - start
            private.execute('COMMIT')
            blocked |= elapsed >= 5_000_000_000
            try:
                writer.result(timeout=5)
            except sqlite3.OperationalError as error:
                if probe != 'legacy' or not blocked or error.sqlite_errorcode != sqlite3.SQLITE_BUSY:
                    raise
                rows = 0
            else:
                rows = 1
            future.result(timeout=5)
            assert private.execute('SELECT count(*) FROM t').fetchone() == (rows,)
            ordinary.close()
            try:
                check()
            except sqlite3.ProgrammingError:
                pass
            else:
                raise AssertionError('closed connection accepted')
            if probe == 'cursor' and blocked:
                raise AssertionError('probe blocked')
            print(json.dumps({'python': sys.version.split()[0], 'sqlite': sqlite3.sqlite_version, 'probe': probe,
                              'blocked_at_5s': blocked, 'elapsed_ns': elapsed, 'closed_refused': True,
                              'ordinary_rows': rows}, sort_keys=True))
        finally:
            private.close()
            ordinary.close()


if __name__ == '__main__':
    main(sys.argv[1])
