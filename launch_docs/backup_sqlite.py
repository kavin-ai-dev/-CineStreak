"""Create a consistent, non-overwriting SQLite snapshot; never upload it."""
import argparse
import os
import sqlite3
from contextlib import closing
from pathlib import Path


def backup(source, output):
    source, output = Path(source).resolve(), Path(output).resolve()
    if not source.is_file() or source == output:
        raise ValueError('Source must be an existing database, distinct from output.')
    if not output.parent.is_dir():
        raise ValueError('Create a private backup directory first.')
    # Exclusive creation, restrictive permissions on POSIX; use private ACLs on Windows.
    fd = os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    try:
        with closing(sqlite3.connect(source.as_uri()+'?mode=ro', uri=True)) as src, closing(sqlite3.connect(output)) as dst:
            src.backup(dst)
            if dst.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
                raise RuntimeError('Backup failed integrity check.')
    except BaseException:
        output.unlink(missing_ok=True)
        raise
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source'); parser.add_argument('output')
    args = parser.parse_args()
    print('Verified SQLite snapshot:', backup(args.source,args.output))
