"""Batch release workflow against scratch repositories and their remotes."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_release as legacy

fx = legacy.fx


class TestMode(legacy.Flow):
    def test_invalid_mode_before_writes(self):
        self.repo(extra_release='  mode: weekly\n')
        before = fx.snapshot(self.work)
        code, doc, raw = self.release('bump', '--to', '0.5.0')
        self.assertEqual(code, 1, raw)
        self.assertEqual(doc['error'], 'bad_settings', raw)
        self.assertRegex(doc['message'], r'weekly.*per-change.*batch')
        self.assertEqual(fx.snapshot(self.work), before)
        proposal = self.work / 'proposal.md'
        proposal.write_text(legacy.section('A change.', fixed=['A fix.']), encoding='utf-8')
        self.assertEqual(self.release('notes', '--proposal', str(proposal))[0], 0)

    def test_batch_refuses_bump(self):
        self.repo(extra_release='  mode: batch\n  auto: true\n')
        before = fx.snapshot(self.work)
        self.assertStops(self.release('bump', '--to', '0.5.0'), 'release prepare')
        self.assertEqual(fx.snapshot(self.work), before)

    def test_batch_conflict_names_prepare(self):
        self.repo(extra_release='  mode: batch\n')
        fx.git(self.work, 'switch', '-c', 'feat/duplicate')
        fx.squash_merge(self.work, 'duplicate', '0.5.0', 12)
        fx.git(self.work, 'switch', 'main')
        fx.squash_merge(self.work, 'landed', '0.5.0', 13)
        fx.git(self.work, 'switch', 'feat/duplicate')
        out = self.release('check', '--main', 'main', '--branch', 'feat/duplicate')
        self.assertStops(out, '0.5.0', 'Remove the bump', 'release prepare')
        self.assertEqual(out[1]['error'], 'version_not_ahead_of_main')


if __name__ == '__main__':
    unittest.main()
