import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.game = self.root / 'game'
        self.game.mkdir()
        (self.game / 'iw7_ship.exe').write_bytes(b'exe')
        shutil.copy(Path(__file__).with_name('iw7.py'), self.root / 'iw7.py')
        self.files = {'zone/a.ff': b'alpha', 'zone/b.ff': b'beta'}
        self.manifest = [dict(path=p, depot=d, size=len(data), sha256=hashlib.sha256(data).hexdigest()) for (p, data), d in zip(self.files.items(), (394621, 537473))]
        (self.root / 'assets.json').write_text(json.dumps(self.manifest))
        self.downloader = self.root / 'downloader'
        self.downloader.write_text('''#!/usr/bin/env python3
import json, os, pathlib, sys
args = sys.argv[1:]
pathlib.Path(os.environ['CALL_LOG']).write_text(json.dumps(args))
files = pathlib.Path(args[args.index('-filelist') + 1]).read_text().splitlines()
stage = pathlib.Path(args[args.index('-dir') + 1])
for name in files:
    p = stage / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b'wrong' if os.environ.get('CORRUPT') else {'zone/a.ff': b'alpha', 'zone/b.ff': b'beta'}[name])
''')
        self.downloader.chmod(0o755)
        self.log = self.root / 'calls.json'

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args, corrupt=False):
        env = os.environ.copy()
        env['CALL_LOG'] = str(self.log)
        if corrupt:
            env['CORRUPT'] = '1'
        return subprocess.run(['python3', str(self.root / 'iw7.py'), str(self.game), *args], capture_output=True, text=True, env=env)

    def put(self, name, data):
        path = self.game / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def test_audit_missing_and_complete(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        for name, data in self.files.items():
            self.put(name, data)
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse(self.log.exists())

    def test_conflict_never_overwritten(self):
        self.put('zone/a.ff', b'local changes')
        result = self.run_cli('--install', '--downloader', str(self.downloader))
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertEqual((self.game / 'zone/a.ff').read_bytes(), b'local changes')

    def test_install_downloads_only_missing_depot(self):
        self.put('zone/a.ff', self.files['zone/a.ff'])
        result = self.run_cli('--install', '--downloader', str(self.downloader))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        args = json.loads(self.log.read_text())
        self.assertIn('537473', args)
        self.assertNotIn('394621', args)
        self.assertEqual((self.game / 'zone/b.ff').read_bytes(), b'beta')
        self.assertTrue(Path(args[args.index('-filelist') + 1]).is_absolute())
        self.assertTrue(Path(args[args.index('-dir') + 1]).is_absolute())

    def test_bad_stage_copies_nothing(self):
        result = self.run_cli('--install', '--downloader', str(self.downloader), corrupt=True)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertFalse((self.game / 'zone/a.ff').exists())
        self.assertFalse((self.game / 'zone/b.ff').exists())

    def test_fastfiles_only_skips_audio(self):
        self.manifest[1]['path'] = 'zone/b.sabs'
        (self.root / 'assets.json').write_text(json.dumps(self.manifest))
        self.put('zone/a.ff', b'alpha')
        self.assertEqual(self.run_cli('--fastfiles-only').returncode, 0)
        self.assertEqual(self.run_cli().returncode, 1)

    def test_rejects_directory_escape(self):
        (self.game / 'zone').symlink_to(self.root, target_is_directory=True)
        result = self.run_cli('--install', '--downloader', str(self.downloader))
        self.assertEqual(result.returncode, 2)
        self.assertFalse(self.log.exists())

    def test_requires_executable(self):
        (self.game / 'iw7_ship.exe').unlink()
        self.assertEqual(self.run_cli().returncode, 2)


if __name__ == '__main__':
    unittest.main()
