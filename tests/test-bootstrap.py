"""Exercise the shipped Windows bootstrap; never installs or launches Codex."""
import base64
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

KIT = Path(__file__).resolve().parents[1]
PS = str(Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe')
CMD = str(Path(os.environ['SystemRoot']) / 'System32/cmd.exe')
NAMES = {'Check-Version.cmd': 'check', 'Install-RTL.cmd': 'install', 'Start-RTL.cmd': 'launch', 'Verify-RTL.cmd': 'verify', 'Update-RTL.cmd': 'update', 'Rollback-RTL.cmd': 'rollback', 'Diagnose-Processes.cmd': 'processes'}
RESULTS = []


def q(value):
    return "'" + str(value).replace("'", "''") + "'"


def command(name):
    line = next(v for v in (KIT / name).read_text(encoding='ascii').splitlines() if ' -Command "' in v)
    return line.split(' -Command "', 1)[1][:-1]


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=KIT)
        self.root = Path(self.temp.name)
        self.fixture = self.root / "Python QA & رضا's PC"
        self.fixture.mkdir()
        self.output = self.fixture / 'chosen.json'
        (self.fixture / 'portable.py').write_text(
            "import sys, json, os\nfrom pathlib import Path\n"
            "Path(os.environ['RTL_BOOTSTRAP_TEST_OUTPUT']).write_text(json.dumps({'executable':sys.executable,'version':list(sys.version_info[:3]),'action':sys.argv[1]}),encoding='utf-8')\n", encoding='utf-8')
        self.env = {**os.environ, 'CODEX_RTL_KIT': str(self.fixture), 'CODEX_RTL_ACTION': 'check',
                    'RTL_BOOTSTRAP_TEST_OUTPUT': str(self.output), 'PYTHONUTF8': '1'}

    def tearDown(self):
        target = self.root.resolve()
        assert target.parent == KIT and target.name.startswith('tmp')
        self.temp.cleanup()

    def scenario(self, name, sources, expected=True, package_root=None):
        packages = "function Get-AppxPackage { @() }; "
        if package_root:
            packages = "function Get-AppxPackage { [pscustomobject]@{InstallLocation=" + q(package_root) + ";Version=[version]'26.1.0.0'} }; "
        discovery = 'function Get-Command { @(' + ','.join('[pscustomobject]@{Source=' + q(source) + '}' for source in sources) + ') }; '
        script = "$ErrorActionPreference='Stop'; " + packages + discovery + command('Check-Version.cmd')
        encoded = base64.b64encode(script.encode('utf-16le')).decode('ascii')
        result = subprocess.run([PS, '-NoProfile', '-NonInteractive', '-EncodedCommand', encoded], env=self.env,
                                capture_output=True, encoding='utf-8', errors='replace', timeout=30)
        if expected:
            self.assertEqual(result.returncode, 0, result.stderr)
            value = json.loads(self.output.read_text(encoding='utf-8'))
            self.assertEqual(Path(value['executable']).resolve(), Path(sys.executable).resolve())
            self.assertGreaterEqual(value['version'][:2], [3, 11])
            self.assertEqual(value['action'], 'check')
        else:
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn('Python 3.11+ was not found', result.stdout)
            self.assertFalse(self.output.exists())
        RESULTS.append({'name': name, 'passed': True})

    def test_multiple_python_results_choose_single_executable(self):
        second = Path(os.environ.get('ProgramFiles', r'C:\Program Files')) / 'Python314/python.exe'
        self.scenario('Multiple Python discovery results choose one scalar executable', [sys.executable, str(second)])

    def test_unusable_first_candidate_is_skipped(self):
        old = self.fixture / 'old-python.cmd'
        old.write_text('@echo off\r\nexit /b 1\r\n', encoding='ascii')
        self.scenario('Failed or unsupported version probe falls through to the next Python', [str(old), sys.executable])

    def test_store_alias_and_missing_path_are_skipped(self):
        alias = self.fixture / 'Microsoft/WindowsApps/python.exe'
        self.scenario('Store alias and missing executable are skipped', [str(alias), str(self.fixture / 'missing.exe'), sys.executable])

    def test_no_python_reports_error_without_running_payload(self):
        self.scenario('No Python reports an error without running the payload', [], expected=False)

    def test_duplicate_python_paths_do_not_form_a_command_array(self):
        self.scenario('Duplicate Python paths never form a command array', [sys.executable, sys.executable])

    def test_missing_bundled_python_falls_back(self):
        self.scenario('Missing bundled Python falls back to an installed Python', [sys.executable], package_root=self.fixture / 'not-installed-runtime')

    def test_all_seven_shipped_cmd_files_execute_fixture_only(self):
        # Real machine discovery plus actual batch-file execution. portable.py is
        # our synthetic probe, so even Install/Start cannot affect a real app.
        for name, action in NAMES.items():
            shutil.copyfile(KIT / name, self.fixture / name)
            if self.output.exists():
                self.output.unlink()
            result = subprocess.run([CMD, '/d', '/c', 'call', str(self.fixture / name)], input='\n', env=self.env,
                                    capture_output=True, encoding='utf-8', errors='replace', timeout=30)
            self.assertEqual(result.returncode, 0, name + ': ' + result.stderr)
            value = json.loads(self.output.read_text(encoding='utf-8'))
            self.assertEqual(value['action'], action)
            RESULTS.append({'name': 'Real CMD wrapper dispatches ' + action + ' to a fixture only', 'passed': True})


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(BootstrapTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    report = {'installerRevision': 3, 'unittestCases': result.testsRun, 'checks': len(RESULTS),
              'passed': result.wasSuccessful(), 'results': RESULTS,
              'scope': 'Shipped CMD bootstrap with controlled discovery results and real batch execution. Codex was not installed, launched, stopped, or modified.'}
    (KIT / 'bootstrap-test-report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    sys.exit(0 if result.wasSuccessful() else 1)
