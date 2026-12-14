"""Installer safety regressions; uses synthetic files only, never launches the app."""
import importlib.util
import json
import subprocess
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

KIT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('portable', KIT / 'portable.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


class InstallerTests(unittest.TestCase):
    def test_rejects_source_containing_kit_before_reading_or_copying(self):
        with patch.object(p.core, 'Asar') as reader:
            with self.assertRaisesRegex(ValueError, 'outside'):
                p.validate_source(KIT.parent)
            reader.assert_not_called()

    def test_rejects_source_inside_kit(self):
        with self.assertRaisesRegex(ValueError, 'outside'):
            p.validate_source(KIT / 'local/app')

    def test_future_app_version_rejected_before_hashing_or_patching(self):
        with patch.object(p.core, 'Asar') as reader, patch.object(p.core, 'plan_changes') as plan:
            reader.return_value.read.return_value = b'{"version":"99.1"}'
            with self.assertRaisesRegex(ValueError, 'Unsupported app version: 99.1'):
                p.validate_source(KIT.parent / 'synthetic-official-app')
            plan.assert_not_called()

    def test_arm64_rejected_before_patching(self):
        with patch.object(p.core, 'Asar') as reader, patch.object(p, 'machine_type', return_value=0xaa64), patch.object(p.core, 'plan_changes') as plan:
            reader.return_value.read.return_value = json.dumps({'version': p.COMPAT['appVersion']}).encode()
            with self.assertRaisesRegex(ValueError, 'x64'):
                p.validate_source(KIT.parent / 'synthetic-official-app')
            plan.assert_not_called()

    def test_matching_version_with_modified_files_rejected(self):
        with patch.object(p.core, 'Asar') as reader, patch.object(p, 'machine_type', return_value=0x8664), patch.object(p.core, 'sha', return_value='changed'), patch.object(p.core, 'plan_changes') as plan:
            reader.return_value.read.return_value = json.dumps({'version': p.COMPAT['appVersion']}).encode()
            with self.assertRaisesRegex(ValueError, 'differs from the tested'):
                p.validate_source(KIT.parent / 'synthetic-official-app')
            plan.assert_not_called()

    def test_runtime_chooses_latest_complete_build_and_skips_broken_one(self):
        items = [{'Name': 'OpenAI.CodexPrimaryRuntime.test', 'Version': v, 'InstallLocation': v}
                 for v in ['26.9.0.0', '26.10.0.0', '27.1.0.0']]
        def info(path):
            if str(path) == '27.1.0.0':
                raise ValueError('incomplete')
            return {'root': str(path)}
        with patch.object(p, 'runtime_info', side_effect=info):
            self.assertEqual(p.find_runtime(items)['root'], '26.10.0.0')

    def test_wrong_runtime_architecture_rejected(self):
        with tempfile.TemporaryDirectory(dir=KIT) as folder:
            root = Path(folder)
            (root / 'runtime.json').write_text(json.dumps({'targetPlatform': 'win32', 'targetArch': 'arm64', 'bundleVersion': '1'}))
            with self.assertRaisesRegex(ValueError, 'Windows x64'):
                p.runtime_info(root)

    def test_incomplete_runtime_rejected(self):
        with tempfile.TemporaryDirectory(dir=KIT) as folder:
            root = Path(folder)
            (root / 'runtime.json').write_text(json.dumps({'targetPlatform': 'win32', 'targetArch': 'x64', 'bundleVersion': '1'}))
            with self.assertRaisesRegex(ValueError, 'incomplete'):
                p.runtime_info(root)

    def test_preexisting_destination_is_not_overwritten(self):
        with tempfile.TemporaryDirectory(dir=KIT) as folder:
            root = Path(folder); local = root / 'local'; stage = local / 'staging'
            stage.mkdir(parents=True); sentinel = stage / 'keep.txt'; sentinel.write_text('keep')
            with patch.multiple(p, KIT=root, LOCAL=local, APP=local / 'app', MANIFEST=root / 'build-manifest.json'), patch.object(p.shutil, 'copytree') as copier:
                with self.assertRaisesRegex(ValueError, 'Destination exists'):
                    p.install((root.parent, None, {}, {}, []), {}, no_shortcut=True)
                copier.assert_not_called()
                self.assertEqual(sentinel.read_text(), 'keep')

    def test_moved_kit_refuses_launch_before_source_access(self):
        with tempfile.TemporaryDirectory(dir=KIT) as folder:
            root = Path(folder); manifest = root / 'manifest.json'
            manifest.write_text(json.dumps({'copy': str(root / 'old-location/app')}))
            with patch.multiple(p, MANIFEST=manifest, APP=root / 'new-location/app'), patch.object(p.core, 'verify_original') as original:
                with self.assertRaisesRegex(ValueError, 'moved'):
                    p.verify()
                original.assert_not_called()

    def test_live_app_guard_never_starts_or_stops_a_process(self):
        with patch.object(p, 'verify', return_value=({}, {})), patch.object(p, 'user_scope', return_value={'elevated': False}), patch.object(p, 'running_own_apps', return_value=2), patch.object(p.subprocess, 'Popen') as start:
            with self.assertRaisesRegex(RuntimeError, 'Close ChatGPT/Codex'):
                p.launch()
            start.assert_not_called()

    def test_process_query_failure_cancels_launch(self):
        with patch.object(p, 'verify', return_value=({}, {})), patch.object(p, 'user_scope', return_value={'elevated': False}), patch.object(p, 'running_own_apps', side_effect=ValueError('query failed')), patch.object(p.subprocess, 'Popen') as start:
            with self.assertRaises(ValueError):
                p.launch()
            start.assert_not_called()

    def test_apostrophe_in_shortcut_target_is_escaped(self):
        self.assertEqual(p.quote_ps("C:\\Users\\Reza's PC & tools"), "'C:\\Users\\Reza''s PC & tools'")

    def test_deep_copy_path_uses_windows_extended_prefix(self):
        self.assertEqual(p.copy_path(KIT), '\\\\?\\' + str(KIT))
        self.assertEqual(p.copy_path('\\\\server\\share\\folder'), '\\\\?\\UNC\\server\\share\\folder')


if __name__ == '__main__':
    unittest.main(verbosity=2)
