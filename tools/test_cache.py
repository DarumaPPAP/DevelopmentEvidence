import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
import cache

AT = dt.datetime(2026, 12, 5, 0, tzinfo=dt.timezone.utc)
IDENTITY = {'repository': 'owner/repo', 'scope': 'benchmark-v1',
            'target_commit': 'a'*40, 'baseline_commit': 'b'*40,
            **{k: 'c'*64 for k in cache.IDENTITY_FIELDS if k.endswith('_sha256')}}


class CacheTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.p, self.meta = self.fixture('DV-20261204-001')

    def fixture(self, id, mode='prospective', status='PASS'):
        p = self.root / 'projects' / 'Demo' / '2026' / id
        p.mkdir(parents=True)
        m = {'id': id, 'project': 'Demo', 'title': 'Test', 'tags': [], 'source_date': '2026-12-04',
             'ingest_mode': mode, 'decision': 'HOLD'}
        (p/'manifest.json').write_text(json.dumps(m))
        (p/'result.json').write_text('{"metric": 42}')
        meta = {'schema_version': 1, 'identity': IDENTITY.copy(),
                'observed_at': '2026-12-04T00:00:00Z', 'valid_until': '2026-12-06T00:00:00Z',
                'execution_status': status, 'result_file': 'result.json',
                'files': [{'path': n, 'sha256': cache.sha(p/n)} for n in ('manifest.json', 'result.json')]}
        return p, meta

    def register(self):
        cache.register(self.root, self.p.name, self.meta, AT)

    def test_exact_and_reordered(self):
        self.register()
        result = cache.lookup(self.root, dict(reversed(list(IDENTITY.items()))), AT)
        self.assertEqual(result['status'], 'HIT_CANDIDATE')
        self.assertFalse(result['skip_execution_authorized'])

    def test_each_identity_change(self):
        self.register()
        for k in IDENTITY:
            with self.subTest(k=k):
                v = ('other/repo' if k == 'repository' else 'other' if k == 'scope' else 'd'*len(IDENTITY[k]))
                self.assertEqual(cache.lookup(self.root, dict(IDENTITY, **{k: v}), AT)['status'], 'MISS')

    def test_missing_identity(self):
        q = IDENTITY.copy()
        del q['external_state_sha256']
        with self.assertRaises(ValueError):
            cache.lookup(self.root, q, AT)

    def test_history_and_retrospective(self):
        self.assertEqual(cache.inventory(self.root, AT)[0]['state'], 'HISTORY_ONLY')
        p, meta = self.fixture('DV-20261204-002', 'retrospective')
        with self.assertRaises(ValueError):
            cache.register(self.root, p.name, meta, AT)

    def test_expiry_boundary(self):
        self.register()
        at = cache.stamp(self.meta['valid_until'])
        self.assertEqual(cache.status(self.p/'manifest.json', at)[0], 'EXPIRED')
        self.assertEqual(cache.lookup(self.root, IDENTITY, at)['status'], 'MISS')

    def test_invalidate_no_overwrite(self):
        self.register()
        cache.invalidate(self.root, self.p.name, 'dependency changed', AT)
        self.assertEqual(cache.lookup(self.root, IDENTITY, AT)['status'], 'MISS')
        self.assertEqual(cache.status(self.p/'manifest.json', AT)[0], 'INVALIDATED')
        with self.assertRaises(ValueError):
            cache.invalidate(self.root, self.p.name, 'again', AT)
        self.assertTrue((self.p/'result.json').exists())

    def test_tamper_or_missing(self):
        self.register()
        (self.p/'result.json').write_text('{"metric": 0}')
        self.assertEqual(cache.status(self.p/'manifest.json', AT)[0], 'BROKEN')
        self.assertEqual(cache.lookup(self.root, IDENTITY, AT)['status'], 'MISS')
        (self.p/'result.json').unlink()
        self.assertEqual(cache.status(self.p/'manifest.json', AT)[0], 'BROKEN')

    def test_multiple_and_failure(self):
        self.register()
        p, meta = self.fixture('DV-20261204-002', status='FAIL')
        cache.register(self.root, p.name, meta, AT)
        r = cache.lookup(self.root, IDENTITY, AT)
        self.assertEqual(r['status'], 'REVIEW_REQUIRED')
        self.assertEqual({x['execution_status'] for x in r['matches']}, {'PASS', 'FAIL'})

    def test_register_no_overwrite(self):
        self.register()
        with self.assertRaises(FileExistsError):
            self.register()

    def test_nonexecuted_and_long_ttl(self):
        for change in ({'execution_status': 'NOT RUN'}, {'valid_until': '2027-01-05T00:00:00Z'}):
            with self.assertRaises(ValueError):
                cache.register(self.root, self.p.name, dict(self.meta, **change), AT)

    def test_unsafe_reference(self):
        self.meta['files'].append({'path': '../secret', 'sha256': 'a'*64})
        with self.assertRaises(ValueError):
            self.register()


if __name__ == '__main__':
    unittest.main()
