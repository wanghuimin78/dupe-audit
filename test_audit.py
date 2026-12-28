import dupe_audit as app
import json
import os
from unittest.mock import patch
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=HERE)
        self.root = Path(temp.name).resolve()
        self.assertEqual(self.root.parent, HERE)
        self.addCleanup(temp.cleanup)

    def test_size_filter(self):
        (self.root / 'only').touch()
        with patch.object(app, 'digest') as digest:
            app.audit(self.root)
            digest.assert_not_called()

    def test_denied(self):
        for name in 'ab':
            (self.root / name).touch()
        with patch.object(app, 'digest', side_effect=PermissionError('denied')):
            self.assertEqual(len(app.audit(self.root)['errors']), 2)

    def make_hardlink(self, source, target):
        try:
            os.link(source, target)
        except PermissionError as exc:
            self.skipTest(f'hard link creation denied: {exc}')

    def test_mock_hardlink_identity(self):
        a, b = self.root / 'a.in', self.root / 'b.in'
        a.touch()
        b.touch()
        original = Path.lstat

        def shared_identity(path):
            return original(a if path == b else path)

        with patch.object(Path, 'lstat', shared_identity):
            report = app.audit(self.root, inputs_only=True)
        self.assertEqual(report['hardlinks'], [{'first': str(a), 'alias': str(b)}])
        self.assertEqual(report['input_paths'], 2)
        self.assertFalse(report['groups'])

    def test_hardlink(self):
        a = self.root / 'a'
        a.touch()
        self.make_hardlink(a, self.root / 'b')
        report = app.audit(self.root)
        self.assertEqual(len(report['hardlinks']), 1)
        self.assertFalse(report['groups'])

    def test_symlink(self):
        try:
            (self.root / 'link').symlink_to(self.root / 'missing')
        except OSError as exc:
            self.skipTest(str(exc))
        self.assertEqual(len(app.audit(self.root)['skipped']), 1)

    def test_mock_link(self):
        with patch.object(app.stat, 'S_ISLNK', return_value=True):
            self.assertTrue(app.audit(self.root)['skipped'])

    def cli(self, path, status, *flags):
        result = subprocess.run([sys.executable, '-B', HERE / 'dupe_audit.py', *flags, path],
                                cwd=self.root, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def test_inputs_only(self):
        sub = self.root / 'sub'
        sub.mkdir()
        for name in ['a.in', 'sub/b.in', 'a.out', 'b.out', 'other.IN', 'data.txt']:
            (self.root / name).write_bytes(b'1 2\n')
        (sub / 'c.in').write_bytes(b'2 1\n')
        report = self.cli(self.root, 0, '--inputs-only')
        self.assertEqual(report['input_paths'], 3)
        self.assertEqual(len(report['groups']), 1)
        self.assertEqual({Path(p).name for p in report['groups'][0]['files']},
                         {'a.in', 'b.in'})
        self.assertNotIn('input_paths', self.cli(self.root, 0))

    def test_no_matching_inputs(self):
        for name in ['a.out', 'b.out']:
            (self.root / name).touch()
        report = self.cli(self.root, 0, '--inputs-only', '--fail-on-duplicates')
        self.assertEqual(report['input_paths'], 0)
        self.assertFalse(report['groups'])

    def test_strict_mode(self):
        for name in ['a.in', 'b.in']:
            (self.root / name).touch()
        report = self.cli(self.root, 3, '--inputs-only', '--fail-on-duplicates')
        self.assertTrue(report['groups'])
        self.cli(self.root / 'missing', 1, '--fail-on-duplicates')

    def test_input_hardlinks(self):
        first = self.root / 'a.in'
        first.touch()
        self.make_hardlink(first, self.root / 'b.in')
        report = self.cli(self.root, 0, '--inputs-only', '--fail-on-duplicates')
        self.assertEqual(report['input_paths'], 2)
        self.assertEqual(len(report['hardlinks']), 1)
        self.assertFalse(report['groups'])

    def test_missing(self):
        self.assertTrue(self.cli(self.root / 'missing', 1)['errors'])

    def test_report(self):
        prefix = b'x' * 1048576
        data = {'a': prefix+b'a', 'b': prefix+b'a', 'c': prefix+b'b'}
        for name, content in data.items():
            (self.root / name).write_bytes(content)
        groups = self.cli(self.root, 0)['groups']
        self.assertEqual(len(groups), 1)
        self.assertEqual([Path(p).name for p in groups[0]['files']], ['a', 'b'])
        self.assertEqual({p.name: p.read_bytes() for p in self.root.iterdir()}, data)
