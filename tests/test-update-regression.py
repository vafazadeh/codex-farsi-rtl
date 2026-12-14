"""Verify copies survive Store source removal while retaining integrity checks."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

KIT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('portable_update', KIT / 'portable.py')
p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)


class UpdateRegression(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=KIT)
        self.root = Path(self.temp.name).resolve()
        self.app = self.root / 'copy'
        self.app.mkdir()
        self.scope = {'sid': 'S-1-5-21-1001', 'profile': str(self.root)}
        self.manifest = self.root / 'manifest.json'
        names = ['app.asar', 'webview.asar', 'ChatGPT.exe', 'Codex.exe', 'owl-app.ini']
        for name in names:
            (self.app / name).write_bytes(('synthetic ' + name).encode())
        value = {'copy': str(self.app), 'source': str(self.root / 'removed-by-store-update'),
                 'windowsUser': self.scope, 'copyFilesSHA256': {name: p.core.sha(self.app / name) for name in names},
                 'patchFilesSHA256': {}, 'runtime': {'root': 'old-runtime'}}
        self.manifest.write_text(json.dumps(value), encoding='utf-8')
        self.paths = patch.multiple(p, APP=self.app, MANIFEST=self.manifest)
        self.paths.start()

    def tearDown(self):
        self.paths.stop()
        assert self.root.parent == KIT and self.root.name.startswith('tmp')
        self.temp.cleanup()

    def test_removed_source_directory_does_not_block_verified_copy(self):
        with patch.object(p.core, 'verify_original', side_effect=AssertionError('Removed source must never be opened')), patch.object(p, 'runtime_info', return_value={'root': 'runtime'}):
            manifest, runtime = p.verify(self.scope)
            self.assertFalse(Path(manifest['source']).exists())
            self.assertEqual(runtime['root'], 'runtime')

    def test_second_archive_tampering_is_still_rejected(self):
        (self.app / 'webview.asar').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'webview.asar'):
            p.verify(self.scope)

    def test_executable_tampering_is_still_rejected(self):
        (self.app / 'ChatGPT.exe').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'ChatGPT.exe'):
            p.verify(self.scope)

    def test_removed_runtime_is_rediscovered_for_current_user(self):
        with patch.object(p, 'runtime_info', side_effect=FileNotFoundError('removed')), patch.object(p, 'packages', return_value=['new-package']), patch.object(p, 'find_runtime', return_value={'root': 'new-runtime'}) as find:
            _, runtime = p.verify(self.scope)
            self.assertEqual(runtime['root'], 'new-runtime')
            find.assert_called_once_with(['new-package'])


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(UpdateRegression)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    (KIT / 'update-test-report.json').write_text(json.dumps({'tests': result.testsRun, 'passed': result.wasSuccessful()}), encoding='utf-8')
    raise SystemExit(0 if result.wasSuccessful() else 1)
