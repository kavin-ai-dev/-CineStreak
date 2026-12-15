import sqlite3
import tempfile
import unittest
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from config.limits94 import address, consume
from launch_docs.backup_sqlite import backup


class Launch94Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.db = self.root/'limits.sqlite3'

    def hit(self, identity='127.0.0.1', bucket='login', now=100):
        return consume(self.db, 'test-secret', bucket, identity, 3, 60, now)

    def test_window(self):
        self.assertEqual([self.hit()[0] for _ in range(4)], [True,True,True,False])
        self.assertEqual(self.hit(), (False,20))
        self.assertEqual(self.hit(now=120), (True,60))

    def test_separate_buckets_and_addresses(self):
        for _ in range(3): self.hit()
        self.assertTrue(self.hit(identity='127.0.0.2')[0])
        self.assertTrue(self.hit(bucket='catalogue')[0])

    def test_concurrent_limit(self):
        with ThreadPoolExecutor(max_workers=6) as pool:
            allowed = list(pool.map(lambda _: self.hit()[0], range(12)))
        self.assertEqual(sum(allowed),3)

    def test_proxy_address(self):
        self.assertEqual(address('127.0.0.1','8.8.8.8'), '127.0.0.1')
        self.assertEqual(address('127.0.0.1','2001:0db8::1',True),'2001:db8::1')
        with self.assertRaises(ValueError): address('127.0.0.1','8.8.8.8, 1.1.1.1',True)

    def test_snapshot(self):
        src, dst = self.root/'live.sqlite3', self.root/'backup.sqlite3'
        with closing(sqlite3.connect(src)) as conn, conn:
            conn.execute('CREATE TABLE example (v TEXT)'); conn.execute("INSERT INTO example VALUES ('preserved')")
        backup(src,dst)
        with closing(sqlite3.connect(dst)) as conn, conn:
            self.assertEqual(conn.execute('SELECT v FROM example').fetchone(),('preserved',))
        with self.assertRaises(FileExistsError): backup(src,dst)
        with self.assertRaises(ValueError): backup(src,src)
