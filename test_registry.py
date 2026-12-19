import unittest
from collections import Counter
from registry import registry,manifest
class RegistryTests(unittest.TestCase):
    def test_count(self): self.assertEqual(len(registry()),200)
    def test_unique(self): self.assertEqual(len({r['id'] for r in registry()}),200)
    def test_per_market(self): self.assertEqual(set(Counter(r['symbol'] for r in registry()).values()),{40})
    def test_implemented(self): self.assertEqual(sum(r['status']=='implemented_in_audit' for r in registry()),200)
    def test_pending(self): self.assertEqual(sum(r['status']=='planned_not_tested' for r in registry()),0)
    def test_hash(self): self.assertEqual(manifest()['sha256'],manifest()['sha256']);self.assertEqual(len(manifest()['sha256']),64)
